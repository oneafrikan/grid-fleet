"""Suite-wide guard: no test may touch the real user's files, scheduler or network tools.

Importing the `helpers` package installs it (see helpers/__init__.py). That covers both
supported commands: `unittest discover -s tests` imports `helpers` while walking the
directory, before any test module, and `unittest tests.<module>` goes through
tests/__init__.py, which imports it. tests/test_isolation.py pins both.

Why it exists: a test once passed {"HOME": <temp>} to load_config, which resolves the
default Claude dir from the PROCESS home, and so uninstalled the statusLine tap from the
real settings.json. Isolating each test is still right; this makes a missed one harmless.

Three layers:
  1. Environment: HOME becomes a throwaway dir, variables that redirect to real locations
     are removed, and refusing stubs for the real tools go first on PATH.
  2. Files: an audit hook refuses reads, listings and changes under any real home, and
     under any location the original override variables named.
  3. Processes: the same hook refuses the real launchctl/systemctl/loginctl/ssh/claude,
     and any child whose HOME, overrides or PATH would lead it back to them.

A refusal raises RealSystemAccess, a BaseException on purpose: product code catches
OSError around file work, and a refusal must never pass for an ordinary failure.

Limits: audit hooks see this process only. A child is checked when it is spawned; what it
does afterwards is not watched, nor is an absolute tool path inside a shell string.
Existence checks (os.stat) raise no audit event, so they are not refused.

Python 3.9, stdlib only.
"""

import atexit
import os
import shutil
import sys
import tempfile

# External commands no test may reach. A fake with one of these names is fine when it
# lives in a test's own temp dir (helpers/fake_ssh.py, helpers/claude_tree.py).
TOOLS = ("launchctl", "systemctl", "loginctl", "ssh", "claude")

# Variables naming a place on disk: remembered (and protected) before being removed.
LOCATION_VARS = ("CLAUDE_CONFIG_DIR", "GRID_FLEET_CLAUDE_DIR", "GRID_FLEET_CONFIG",
                 "GRID_FLEET_STATE_DIR", "XDG_CONFIG_HOME", "XDG_STATE_HOME")
# Everything removed from the test process. The last two are how `systemctl --user` finds
# the real user's service manager.
DROPPED_VARS = LOCATION_VARS + ("GRID_FLEET_CLAUDE_BIN", "GRID_FLEET_NOW",
                                "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS")

_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND

# Audit events that change the filesystem: event -> ((path arg, dir_fd arg or None), ...).
# "Entry" events act on the directory entry itself, so a final symlink is not followed.
_ENTRY_EVENTS = {
    "os.remove": ((0, 1),),
    "os.rmdir": ((0, 1),),
    "os.mkdir": ((0, 2),),
    "os.rename": ((0, 2), (1, 3)),  # also os.replace
    "os.link": ((0, 2), (1, 3)),
    "os.symlink": ((1, 2),),  # only the new link; its target string touches nothing
    "shutil.rmtree": ((0, None),),
}
_FOLLOW_EVENTS = {
    "os.chmod": ((0, 2),),
    "os.chown": ((0, 3),),
    "os.utime": ((0, 3),),
    "os.truncate": ((0, None),),
}


def _within(path, root):
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


def _longest(path, roots):
    """Length of the most specific root containing `path`; 0 if none does."""
    return max([len(r) for r in roots if _within(path, r)] or [0])


def _text(value):
    return os.fsdecode(os.fspath(value))


class _Guard:
    def __init__(self):
        # Imported here: only needed once, and pwd is POSIX-only like the tool itself.
        import pwd

        # -- what was real, captured before the environment is rewritten ------------
        homes = [os.environ.get("HOME", "")]
        try:
            homes.append(pwd.getpwuid(os.getuid()).pw_dir)  # used when HOME is unset
        except KeyError:
            pass
        self.REAL_HOMES = tuple(sorted(
            {os.path.realpath(h) for h in homes
             if os.path.isabs(h) and os.path.realpath(h) != os.sep}))
        protected = set(self.REAL_HOMES)
        for var in LOCATION_VARS:
            value = os.environ.get(var, "")
            if not value:
                continue
            if var.startswith("XDG_"):  # shared dirs: protect only what is ours there
                for sub in ("grid-fleet", "systemd"):
                    protected.add(os.path.realpath(os.path.join(value, sub)))
            else:
                protected.add(os.path.realpath(value))
        self.protected = tuple(protected)

        # -- the sandbox -----------------------------------------------------------
        self.temp = os.path.realpath(tempfile.gettempdir())
        base = os.path.realpath(tempfile.mkdtemp(prefix="gf-test-guard-"))
        self.SANDBOX_HOME = os.path.join(base, "home")
        self.STUB_DIR = os.path.join(base, "bin")
        os.mkdir(self.SANDBOX_HOME, 0o700)
        os.mkdir(self.STUB_DIR, 0o700)
        # Stubs catch what the hook cannot see: a tool called by name from a shell child.
        for tool in TOOLS:
            stub = os.path.join(self.STUB_DIR, tool)
            with open(stub, "w") as fh:
                fh.write("#!/bin/sh\necho 'grid-fleet tests: refused real %s' >&2\n"
                         "exit 97\n" % tool)
            os.chmod(stub, 0o700)
        owner = os.getpid()  # a forked child must not remove its parent's sandbox
        atexit.register(lambda: os.getpid() == owner and shutil.rmtree(base, True))

        # -- places that stay usable even when they sit inside a real home -----------
        # The repo under test, temp dirs and the Python installation (bytecode caches).
        # The most specific root wins, so a real home under the temp dir stays protected.
        repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
        allowed = [repo, self.temp, base, os.devnull, sys.prefix, sys.base_prefix,
                   sys.exec_prefix, getattr(sys, "pycache_prefix", None)]
        self.allowed = tuple(os.path.realpath(a) for a in allowed if a)

        for var in DROPPED_VARS:
            os.environ.pop(var, None)
        os.environ["HOME"] = self.SANDBOX_HOME
        os.environ["PATH"] = self.STUB_DIR + os.pathsep + os.environ.get("PATH", os.defpath)

        class RealSystemAccess(BaseException):
            """A test tried to reach something real. The test (or harness) is wrong."""

        self.RealSystemAccess = RealSystemAccess

    # -- files -------------------------------------------------------------------

    def is_protected(self, real):
        """True if the resolved path is under a protected root and no more specific
        allowed root covers it."""
        deny = _longest(real, self.protected)
        return bool(deny) and _longest(real, self.allowed) <= deny

    def _refuse(self, what):
        raise self.RealSystemAccess("test isolation: refused %s" % what)

    def _check_path(self, event, path, write, follow=True, listing=False):
        path = os.path.abspath(_text(path))
        if follow:
            real = os.path.realpath(path)
        else:
            real = os.path.join(os.path.realpath(os.path.dirname(path)), os.path.basename(path))
        if not self.is_protected(real):
            return
        if not write:
            # The import system must still read from sys.path, which may include a user
            # site-packages dir inside a real home. An entry that IS a protected root
            # (running from the home dir) only allows listing its names.
            entries = [os.path.realpath(e or os.curdir) for e in sys.path if isinstance(e, str)]
            if listing and real in entries:
                return
            deny = _longest(real, self.protected)
            if _longest(real, entries) > deny:
                return
        self._refuse("%s of a real location (%s): %s"
                     % ("a change" if write else "a read", event, real))

    # -- processes ---------------------------------------------------------------

    def _is_fake(self, resolved):
        """A test's own stand-in for a tool: in a temp dir, and not our refusing stub."""
        real = os.path.realpath(resolved)
        return (_within(real, self.temp) and not self.is_protected(real)
                and not _within(real, self.STUB_DIR))

    def _check_spawn(self, program, env):
        env = os.environ if env is None else env
        env = {_text(k): _text(v) for k, v in env.items()}
        program = _text(program)
        home = env.get("HOME", "")
        # No HOME is as bad as the real one: expanduser then asks the password database.
        if not os.path.isabs(home) or self.is_protected(os.path.realpath(home)):
            self._refuse("child %r without a sandboxed HOME (HOME=%r)" % (program, home))
        for var in LOCATION_VARS:
            value = env.get(var, "")
            if value and self.is_protected(os.path.realpath(value)):
                self._refuse("child %r with %s pointing at a real location" % (program, var))
        path = env.get("PATH", os.defpath)
        name = os.path.basename(program)
        if name in TOOLS:
            target = program if os.sep in program else shutil.which(name, path=path)
            if target and not self._is_fake(target):
                self._refuse("the real %s" % name)
        # The child's own PATH must not lead to a real tool either.
        for tool in TOOLS:
            found = shutil.which(tool, path=path)
            if found and not (self._is_fake(found)
                              or _within(os.path.realpath(found), self.STUB_DIR)):
                self._refuse("child %r whose PATH reaches the real %s; put the guard's "
                             "STUB_DIR first on its PATH" % (program, tool))

    # -- the hook ----------------------------------------------------------------

    def hook(self, event, args):
        if event == "open":
            path, mode, flags = args
            if isinstance(path, int):  # wrapping an already open descriptor
                return
            write = bool(flags & _WRITE_FLAGS)
            # mode None is os.open: a relative read there is usually relative to a dir_fd
            # (rmtree walking a tree), which this event does not report.
            if mode is None and not write and not os.path.isabs(_text(path)):
                return
            self._check_path(event, path, write)
        elif event in ("os.listdir", "os.scandir"):
            if not isinstance(args[0], int):
                self._check_path(event, "." if args[0] is None else args[0],
                                 write=False, listing=True)
        elif event in _ENTRY_EVENTS or event in _FOLLOW_EVENTS:
            follow = event in _FOLLOW_EVENTS
            table = _FOLLOW_EVENTS if follow else _ENTRY_EVENTS
            for index, fd_index in table[event]:
                path = args[index]
                if isinstance(path, int):
                    continue
                dir_fd = args[fd_index] if fd_index is not None and fd_index < len(args) else None
                if dir_fd not in (None, -1) and not os.path.isabs(_text(path)):
                    continue  # inside a tree whose top was already checked
                self._check_path(event, path, write=True, follow=follow)
        elif event == "subprocess.Popen":
            self._check_spawn(args[0], args[3])
        elif event in ("os.posix_spawn", "os.exec"):
            self._check_spawn(args[0], args[2])
        elif event == "os.system":
            self._refuse("os.system (use subprocess, which can be checked)")


# One guard per process, even if this file is imported under two package names: a second
# install would mistake the first sandbox for the real home.
_guard = getattr(sys, "_grid_fleet_test_guard", None)
if _guard is None:
    _guard = sys._grid_fleet_test_guard = _Guard()
    sys.addaudithook(_guard.hook)  # cannot be removed, which is the point

RealSystemAccess = _guard.RealSystemAccess
REAL_HOMES = _guard.REAL_HOMES
SANDBOX_HOME = _guard.SANDBOX_HOME
STUB_DIR = _guard.STUB_DIR
