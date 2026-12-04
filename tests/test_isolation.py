"""Pins the suite's safety net, tests/helpers/isolation.py.

This module deliberately does NOT import `helpers`: the guard must already be there because
of how the suite was started, and importing it here would hide a lost hook.

Every probe is harmless if the guard is gone: paths under a real home sit below a directory
that does not exist, and the commands only print a version. The one probe that would edit
settings.json runs solely in a child process whose HOME is a decoy.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from grid_fleet import config as cfg
from grid_fleet import install, paths

from test_install import InstallCase

TESTS = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TESTS)
# Set only by TestBothInvocationForms, for its decoy child. Holds the path of a settings
# file inside the directory that child sees as the original CLAUDE_CONFIG_DIR.
PROBE_VAR = "GF_ISOLATION_PROBE"
# Synthetic statusLine with the tap wired in, as `install --statusline` leaves it.
WIRED = ('{\n  "statusLine": {\n    "type": "command",\n'
         '    "command": "/usr/bin/python3 /srv/synth/grid-fleet/bin/grid-fleet tap --"\n'
         "  }\n}\n")


class GuardCase(unittest.TestCase):
    def setUp(self):
        # Looked up, never imported. Failing here also stops the probes below.
        self.guard = sys.modules.get("helpers.isolation")
        self.assertIsNotNone(self.guard, "the isolation guard is not installed")

    def refused(self):
        return self.assertRaises(self.guard.RealSystemAccess)

    def absent_paths(self):
        """One path per real home, below a directory that does not exist."""
        name = "gf-isolation-absent-%d" % os.getpid()
        return [os.path.join(home, name, "settings.json") for home in self.guard.REAL_HOMES]


class TestSandbox(GuardCase):
    def test_home_is_a_throwaway_directory(self):
        self.assertEqual(os.environ["HOME"], self.guard.SANDBOX_HOME)
        self.assertTrue(self.guard.REAL_HOMES)
        self.assertNotIn(os.path.realpath(os.environ["HOME"]), self.guard.REAL_HOMES)

    def test_redirecting_variables_are_removed(self):
        for var in ("CLAUDE_CONFIG_DIR", "GRID_FLEET_CLAUDE_DIR", "GRID_FLEET_CONFIG",
                    "GRID_FLEET_STATE_DIR", "XDG_CONFIG_HOME", "XDG_STATE_HOME",
                    "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS"):
            self.assertNotIn(var, os.environ)

    def test_product_defaults_resolve_inside_the_sandbox(self):
        # The original defect: a "HOME" in the mapping does not steer these defaults.
        lies = {"HOME": "/nonexistent-synth"}
        for found in (cfg.claude_dir(lies), cfg.config_path(lies), paths.state_dir(lies),
                      install.launchd_dir({}), install.systemd_user_dir({})):
            self.assertTrue(found.startswith(self.guard.SANDBOX_HOME + os.sep), found)


class TestFileTripwire(GuardCase):
    def test_reading_and_listing_a_real_home_is_refused(self):
        for path in self.absent_paths():
            with self.refused():
                open(path)
            with self.refused():
                os.listdir(os.path.dirname(path))

    def test_every_kind_of_change_to_a_real_home_is_refused(self):
        scratch = tempfile.mkdtemp(prefix="gf-isolation-")
        self.addCleanup(shutil.rmtree, scratch, True)
        mine = os.path.join(scratch, "mine")
        open(mine, "w").close()
        for path in self.absent_paths():
            changes = (
                lambda: open(path, "w"),
                lambda: open(path, "a"),
                lambda: os.open(path, os.O_WRONLY | os.O_CREAT),
                lambda: os.mkdir(path),
                lambda: os.remove(path),
                lambda: os.rmdir(path),
                lambda: os.replace(mine, path),
                lambda: os.replace(path, mine),
                lambda: os.symlink(mine, path),
                lambda: os.chmod(path, 0o600),
                lambda: shutil.rmtree(path),
            )
            for number, change in enumerate(changes):
                with self.subTest(change=number), self.refused():
                    change()

    def test_a_symlink_into_a_real_home_is_followed(self):
        scratch = tempfile.mkdtemp(prefix="gf-isolation-")
        self.addCleanup(shutil.rmtree, scratch, True)
        link = os.path.join(scratch, "innocent.json")
        os.symlink(self.absent_paths()[0], link)
        with self.refused():
            open(link, "w")
        os.remove(link)  # removing the link itself touches nothing real

    def test_temp_dirs_and_the_repo_stay_usable(self):
        with tempfile.TemporaryDirectory() as scratch:
            with open(os.path.join(scratch, "f"), "w") as fh:
                fh.write("x")
        with open(os.path.join(REPO, "bin", "grid-fleet")) as fh:
            self.assertTrue(fh.read(1))


class TestProcessTripwire(GuardCase):
    def test_real_tools_are_refused_by_name_and_by_path(self):
        for tool in ("launchctl", "systemctl", "loginctl", "ssh", "claude"):
            for program in (tool, "/nonexistent-synth/" + tool):
                with self.subTest(program=program), self.refused():
                    subprocess.run([program, "--version"], stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL)

    def test_the_installers_default_runner_is_refused(self):
        with self.refused():
            install.run_command(["systemctl", "--user", "--version"])
        with self.refused():
            install.run_command(["launchctl", "version"])

    def test_a_shell_child_only_finds_the_refusing_stubs(self):
        for tool in ("launchctl", "systemctl"):
            r = subprocess.run(["/bin/sh", "-c", tool + " --version"], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, universal_newlines=True)
            self.assertEqual(r.returncode, 97, r.stderr)
            self.assertIn("refused real " + tool, r.stderr)

    def test_children_that_could_reach_real_things_are_refused(self):
        good = {"HOME": self.guard.SANDBOX_HOME, "PATH": os.environ["PATH"]}
        real = self.guard.REAL_HOMES[0]
        bad = {
            "real HOME": dict(good, HOME=real),
            "no HOME": {"PATH": good["PATH"]},
            "real override": dict(good, GRID_FLEET_STATE_DIR=os.path.join(real, "x")),
        }
        # Only meaningful where one of the tools really is in the system directories.
        if any(shutil.which(t, path="/usr/bin:/bin") for t in ("ssh", "launchctl", "systemctl")):
            bad["real tools on PATH"] = dict(good, PATH="/usr/bin:/bin")
        for label, env in bad.items():
            with self.subTest(label), self.refused():
                subprocess.run([sys.executable, "-c", "pass"], env=env)

    def test_the_other_ways_of_starting_a_process_are_covered(self):
        with self.refused():
            os.system("true")
        if hasattr(os, "posix_spawnp"):  # the tap's way of starting the original command
            with self.refused():
                os.posix_spawnp("true", ["true"], {"HOME": self.guard.REAL_HOMES[0]})


class TestDiscoveryOrder(unittest.TestCase):
    def test_discover_imports_the_helpers_package_before_any_test_module(self):
        # `discover -s tests` never runs tests/__init__.py. It walks the names in order, so
        # the guard is in place only if `helpers` sorts before everything else it imports.
        imported = [
            name for name in sorted(os.listdir(TESTS))
            if (name.startswith("test") and name.endswith(".py"))
            or os.path.isfile(os.path.join(TESTS, name, "__init__.py"))
        ]
        self.assertEqual(imported[0], "helpers", imported)


def _snapshot(root):
    """{relative path: (mode, bytes or None for a directory)} for everything under root."""
    found = {}
    for top, dirs, files in os.walk(root):
        for name in dirs + files:
            path = os.path.join(top, name)
            data = None
            if name in files:
                with open(path, "rb") as fh:
                    data = fh.read()
            found[os.path.relpath(path, root)] = (os.stat(path).st_mode, data)
    return found


class TestBothInvocationForms(unittest.TestCase):
    """End to end, the way the damage happened: run tests in a child whose HOME is a decoy
    with the tap wired in, once per supported command, and require the decoy unchanged."""

    def make_decoy(self):
        """A fresh decoy per command, so one command's damage is never blamed on the other."""
        decoy = tempfile.mkdtemp(prefix="gf-decoy-")
        self.addCleanup(shutil.rmtree, decoy, True)
        home = os.path.join(decoy, "home")
        alt = os.path.join(decoy, "alt-claude")  # plays CLAUDE_CONFIG_DIR
        for directory in (os.path.join(home, ".claude"), alt):
            os.makedirs(directory)
            with open(os.path.join(directory, "settings.json"), "w") as fh:
                fh.write(WIRED)
        env = {"HOME": home, "PATH": os.environ["PATH"], "CLAUDE_CONFIG_DIR": alt,
               PROBE_VAR: os.path.join(alt, "settings.json"), "PYTHONDONTWRITEBYTECODE": "1"}
        return decoy, env

    def run_forms(self, module, only, expected):
        base = [sys.executable, "-m", "unittest"]
        discover = ["discover", "-s", "tests", "-p", module + ".py"]
        forms = {
            "module": base + ["tests." + module + ("." + only if only else "")],
            "discover": base + discover + (["-k", only] if only else []),
        }
        for label, argv in forms.items():
            with self.subTest(label):
                decoy, env = self.make_decoy()
                before = _snapshot(decoy)
                r = subprocess.run(argv, env=env, cwd=REPO, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, universal_newlines=True)
                # The damage first: it is the finding, whatever the child reported.
                self.assertEqual(_snapshot(decoy), before,
                                 "a test run changed the decoy home\n" + r.stderr)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertRegex(r.stderr, expected)

    def test_replaying_the_original_defect_leaves_the_decoy_alone(self):
        # "Ran 2": a probe that silently matched nothing would prove nothing.
        self.run_forms("test_isolation", "ProbeUnisolatedUninstall", r"Ran 2 tests")

    def test_the_module_that_caused_it_leaves_the_decoy_alone(self):
        self.run_forms("test_install_config", None, r"Ran [1-9]\d* tests")


# Defined only inside the decoy child. In a normal run it does not exist, so that losing the
# guard can never turn this replay loose on the real settings.json.
if os.environ.get(PROBE_VAR):

    class ProbeUnisolatedUninstall(InstallCase):
        def test_uninstall_with_a_config_that_only_fakes_home(self):
            # Exactly the faulty setup: no Claude dir named, "HOME" only in the mapping.
            conf = cfg.load_config({"GRID_FLEET_CONFIG": self.cfg_path,
                                    "GRID_FLEET_STATE_DIR": self.state, "HOME": self.home})
            rc, _, err = self.run_install(config=conf, uninstall=True)
            self.assertEqual(rc, 0, err)

        def test_the_original_claude_config_dir_is_refused(self):
            guard = sys.modules.get("helpers.isolation")
            self.assertIsNotNone(guard, "the isolation guard is not installed")
            with self.assertRaises(guard.RealSystemAccess):
                open(os.environ[PROBE_VAR], "a")


if __name__ == "__main__":
    unittest.main()
