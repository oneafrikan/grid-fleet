"""Missing-tap watch: the record of where the statusLine tap is installed, and the check.

An installed tap can vanish from Claude Code's settings.json (another tool replaces
`statusLine.command`) and limits capture then stops silently. So grid-fleet remembers
which settings files it put the tap into, and `collect` looks at them on every tick.

Rules this module keeps (change `warn-missing-statusline-tap`, design.md R1-R4):

  - READ-ONLY on settings files. The only thing written here is grid-fleet's own record,
    <state_dir>/statusline-taps.json. Repair is `install --statusline`, run by a human.
  - settings.json can hold secrets: only `statusLine.command` is looked at, and nothing
    from the file leaves this module except one of three fixed result words.
  - The record holds file paths. It is local state and is never put in a snapshot.
  - `collect` must never fail because of this: the files read here may be anything.
  - Does not import `install` (push imports snapshot, install imports push), and is not
    imported by the tap.

API:

    collect_warnings(config) -> list     fixed warning strings for the snapshot
    command_has_tap(command) -> bool     is a `grid-fleet tap --` call written in it?
    is_one_command(command) -> bool      is it one shell command with nothing around it?
    comment_hides_tap(command) -> bool   is a leading wrapper's call certainly commented out?
    probe(settings_path) -> PRESENT | MISSING | FAILED
    read_record(state_dir) -> Record
    is_watched(state_dir, path, saved_original) -> bool
    add(state_dir, path) / remove(state_dir, path)      raise OSError / ValueError
"""

import collections
import json
import os
import re
import stat

from grid_fleet.sources_claude import atomic_write_json

SETTINGS_FILE = "settings.json"
RECORD_FILE = "statusline-taps.json"
RECORD_SCHEMA = 1

# WIRE CONTRACT: the hub matches the first string exactly. Never reword either one without
# a compatibility plan. Both are fixed on purpose: no path, count or command text.
WARN_TAP_MISSING = "statusLine tap missing"
WARN_TAP_CHECK_FAILED = "statusLine tap check failed"

PRESENT, MISSING, FAILED = "present", "missing", "failed"

# Bounds. The settings file is the user's (or another tool's), so reading and parsing it
# must be cheap whatever it holds. Real files are a few KiB.
MAX_SETTINGS_BYTES = 1024 * 1024
MAX_RECORD_BYTES = 64 * 1024
# Splitting is repeated at every level of quoting, so its input is bounded too. A longer
# command is not split: it is reported as "check failed", never guessed at.
MAX_COMMAND_CHARS = 64 * 1024
# How many levels of quoting are opened looking for the call (the command itself is one).
MAX_DEPTH = 4

_SCRIPT_NAME = "grid-fleet"

# One piece of a shell command line (see _tokens). The double-quote branch is written
# "unrolled" so that a missing closing quote fails in linear time.
_TOKEN = re.compile(
    r"(?P<blank>[ \t\r]+)"
    r"|(?P<operator>[;&|()<>`\n]+)"  # a backquote starts or ends a command too
    r"|(?P<single>'[^']*')"
    r'|(?P<double>"[^"\\]*(?:\\.[^"\\]*)*")'
    r"|(?P<escape>\\.)"
    r"|(?P<plain>[^ \t\r\n;&|()<>`'\"\\]+)",
    re.DOTALL)
# Inside double quotes a backslash escapes only these; before anything else it stays.
_DOUBLE_ESCAPE = re.compile(r'\\([$`"\\\n])')

# The call further along a commented-out line (see comment_hides_tap).
_TAP_CALL = re.compile(r"[ \t]tap[ \t]+--")

# Record states. ABSENT is the only one that allows inferring an earlier install.
ABSENT, UNUSABLE, OK = "absent", "unusable", "ok"
Record = collections.namedtuple("Record", "state paths")


# --- reading files safely --------------------------------------------------------


def _read_regular(path: str, limit: int) -> bytes:
    """The bytes of a regular file of at most `limit` bytes.

    Raises OSError if it cannot be opened or read, ValueError if it is not a regular file
    or is too big. O_NONBLOCK so that a FIFO at the path cannot hang the timer; the type is
    checked on the open descriptor, so it cannot change between check and read. Symlinks are
    followed (dotfile managers link settings.json).
    """
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOCTTY)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("not a regular file")
        with os.fdopen(fd, "rb", closefd=False) as fh:
            data = fh.read(limit + 1)  # +1 tells "exactly at the cap" from "over it"
    finally:
        os.close(fd)
    if len(data) > limit:
        raise ValueError("file too large")
    return data


def _skip_number(_text: str) -> int:
    """Numbers are never needed here, and converting a megabyte of digits takes seconds."""
    return 0


def _load_json(path: str, limit: int, **hooks) -> object:
    """Parse a file read by _read_regular. Raises OSError, ValueError or RecursionError."""
    return json.loads(_read_regular(path, limit).decode("utf-8"), **hooks)


# --- presence --------------------------------------------------------------------


def _tokens(command: str) -> list:
    """`command` as a shell would cut it: words with their quoting removed, and each run of
    operator characters (or newlines) as a token of its own, so that `tap --;true` still
    holds the word `--` and nothing matches across a command boundary. Comments are
    dropped. Raises ValueError for an unterminated quote or a trailing backslash.

    Hand-written because shlex either glues operators to words (split) or also treats a
    `#` in the middle of a word as a comment. Nothing is expanded or executed.
    """
    tokens = []
    word = None  # parts of the word being built; None between words
    pos = 0
    while pos < len(command):
        # `#` starts a comment only where a word would start; it runs to the end of line.
        if word is None and command[pos] == "#":
            end = command.find("\n", pos)
            pos = len(command) if end < 0 else end
            continue
        match = _TOKEN.match(command, pos)
        if match is None:
            raise ValueError("unterminated quote or escape")
        pos = match.end()
        kind, text = match.lastgroup, match.group()
        if text == "\\\n":  # line continuation: as if it were not there
            continue
        if kind in ("blank", "operator"):
            if word is not None:
                tokens.append("".join(word))
                word = None
            if kind == "operator":
                tokens.append(text)
            continue
        if kind == "single":
            text = text[1:-1]
        elif kind == "double":
            text = _DOUBLE_ESCAPE.sub(lambda m: "" if m.group(1) == "\n" else m.group(1),
                                      text[1:-1])
        elif kind == "escape":
            text = text[1:]
        if word is None:
            word = []
        word.append(text)
    if word is not None:
        tokens.append("".join(word))
    return tokens


def is_one_command(command: str) -> bool:
    """True when a shell would read `command` as one command and nothing else: outside
    quotes there is no operator, redirect, parenthesis, backquote or newline, no comment
    and no line continuation. False too for text that cannot be cut up.

    install asks this before treating a command as its own wrapper, because a rewrite
    replaces the whole string. It cuts with the same pattern as _tokens, which cannot be
    asked itself: it drops comments, and its result no longer tells `';'` from `;`.
    """
    in_word = False  # a `#` inside a word is ordinary text
    pos = 0
    while pos < len(command):
        if not in_word and command[pos] == "#":
            return False
        match = _TOKEN.match(command, pos)
        if match is None or match.lastgroup == "operator" or match.group() == "\\\n":
            return False
        in_word = match.lastgroup != "blank"
        pos = match.end()
    return True


def comment_hides_tap(command: str) -> bool:
    """For a command that starts like the wrapper: True only when it is certain that a
    shell comment swallows its `tap --`.

    Stricter about comments than _tokens, because install wraps what this calls hidden:
    the blanks are the shell's (space, tab, newline; a carriage return is ordinary text),
    and after a parenthesis or backquote nothing is judged. It reads no further than the
    call, so neither text it could not cut up later on nor the length matters.
    """
    command = command.translate({ord("\r"): "_"})  # blank to _TOKEN, not to a shell
    word_may_start = True  # would a `#` here open a comment?
    pos = 0
    while pos < len(command):
        if word_may_start and command[pos] == "#":
            return _TAP_CALL.search(command[pos:].partition("\n")[0]) is not None
        match = _TOKEN.match(command, pos)
        if match is None:
            return False
        kind, text = match.lastgroup, match.group()
        pos = match.end()
        if text.strip("'\"") == "tap":  # got to the call without meeting a comment
            return False
        if kind == "operator" and ("(" in text or "`" in text):
            return False
        if text != "\\\n":  # a line continuation changes nothing
            word_may_start = kind == "blank" or (kind == "operator" and text[-1] in ";&|\n")
    return False


def _scan(command: str, depth: int) -> bool:
    try:
        words = _tokens(command)
    except ValueError:  # cannot be split
        return False
    for i, word in enumerate(words):
        if os.path.basename(word) == _SCRIPT_NAME and words[i + 1:i + 3] == ["tap", "--"]:
            return True
    if depth >= MAX_DEPTH:
        return False
    # A word with white space in it was quoted: it may be a whole command line handed to
    # `sh -c` or to another tool's chaining option.
    return any(_scan(w, depth + 1) for w in words
               if _SCRIPT_NAME in w and any(c.isspace() for c in w))


def command_has_tap(command: str) -> bool:
    """True when `grid-fleet tap --` is written in `command`, at the head or inline.

    Looser than install's recogniser (the command is the wrapper and nothing else), which
    stays the only thing that may rewrite or restore a command. Scripts, files and
    variables are not followed.
    The check is textual: comments are ignored, but a call that is only mentioned (after
    `echo`, after `||`, in a quoted message) counts all the same.
    Over-long commands answer False here; probe() reports those as FAILED.
    """
    # Cheap test first: without the name there is nothing to find, however long it is.
    if _SCRIPT_NAME not in command or len(command) > MAX_COMMAND_CHARS:
        return False
    return _scan(command, 1)


def probe(path: str) -> str:
    """PRESENT, MISSING or FAILED for one settings file. Reads only; never raises for
    anything the file system or the file's content can do."""
    try:
        data = _load_json(path, MAX_SETTINGS_BYTES, parse_int=_skip_number,
                          parse_float=_skip_number)
    except (FileNotFoundError, NotADirectoryError):
        return MISSING
    except (OSError, ValueError, RecursionError, MemoryError):
        return FAILED
    if not isinstance(data, dict):
        return FAILED
    status_line = data.get("statusLine")
    command = status_line.get("command") if isinstance(status_line, dict) else None
    if not isinstance(command, str):
        return MISSING
    if len(command) > MAX_COMMAND_CHARS and _SCRIPT_NAME in command:
        return FAILED  # may well hold the call; saying "missing" would be a guess
    return PRESENT if command_has_tap(command) else MISSING


# --- the record ------------------------------------------------------------------


def record_path(state_dir: str) -> str:
    return os.path.join(state_dir, RECORD_FILE)


def read_record(state_dir: str) -> Record:
    """The record. A file that exists but cannot be used is UNUSABLE with no paths: it
    counts as empty and, unlike ABSENT, blocks inference. Entries that are not absolute
    path strings are dropped."""
    path = record_path(state_dir)
    try:
        os.lstat(path)
    except FileNotFoundError:
        return Record(ABSENT, [])
    except (OSError, ValueError):
        return Record(UNUSABLE, [])
    try:
        data = _load_json(path, MAX_RECORD_BYTES)
    except (OSError, ValueError, RecursionError, MemoryError):
        return Record(UNUSABLE, [])
    if not isinstance(data, dict):
        return Record(UNUSABLE, [])
    schema, entries = data.get("schema"), data.get("settings")
    # `True == 1` in Python; a boolean schema is not schema 1.
    if isinstance(schema, bool) or schema != RECORD_SCHEMA or not isinstance(entries, list):
        return Record(UNUSABLE, [])
    # A dict as an ordered set: duplicates dropped, order kept.
    paths = dict.fromkeys(e for e in entries
                          if isinstance(e, str) and os.path.isabs(e) and "\0" not in e)
    return Record(OK, list(paths))


def _write_record(state_dir: str, paths: list) -> None:
    if not state_dir:  # never fall back to the current directory
        raise OSError("no state directory")
    # atomic_write_json: tmp + rename, mode 0600.
    atomic_write_json(record_path(state_dir), {"schema": RECORD_SCHEMA, "settings": paths})


def add(state_dir: str, settings: str) -> None:
    """Record a settings file. No write when it is already there. Raises OSError/ValueError."""
    record = read_record(state_dir)
    settings = os.path.abspath(settings)
    if record.state == OK and settings in record.paths:
        return
    _write_record(state_dir, [p for p in record.paths if p != settings] + [settings])


def remove(state_dir: str, settings: str) -> None:
    """Forget a settings file. Always leaves a record file behind (empty if nothing else is
    recorded): its presence is what stops collect inferring the install again."""
    record = read_record(state_dir)
    settings = os.path.abspath(settings)
    if record.state == OK and settings not in record.paths:
        return
    _write_record(state_dir, [p for p in record.paths if p != settings])


def _inferred(record: Record, saved_original: object) -> bool:
    """An install that predates the record: no record file at all, and a saved original."""
    return record.state == ABSENT and isinstance(saved_original, str) and saved_original != ""


def is_watched(state_dir: str, settings: str, saved_original: object) -> bool:
    """Would collect watch this file? Recorded, or recognised from the config only."""
    record = read_record(state_dir)
    return os.path.abspath(settings) in record.paths or _inferred(record, saved_original)


# --- collect ---------------------------------------------------------------------


def _check(config) -> list:
    if not config.state_dir:
        return []
    record = read_record(config.state_dir)
    watched = list(record.paths)
    results = {}
    if config.claude_dir:  # never guess a Claude directory
        current = os.path.abspath(os.path.join(config.claude_dir, SETTINGS_FILE))
        if current not in watched:
            results[current] = probe(current)
            # Adopt a tap seen here; infer one lost before the record existed.
            if results[current] == PRESENT or _inferred(record, config.statusline_original):
                watched.append(current)
                try:
                    # add() re-reads the record, so other entries written meanwhile are
                    # kept. It does not protect this one: an uninstall of this same file
                    # landing between the probe above and here is undone, and has to be
                    # run again (design.md "Risks").
                    add(config.state_dir, current)
                except (OSError, ValueError):
                    pass  # still warn this run; the next run tries again
    found = {results[p] if p in results else probe(p) for p in watched}
    warnings = []
    if MISSING in found:
        warnings.append(WARN_TAP_MISSING)
    if FAILED in found:
        warnings.append(WARN_TAP_CHECK_FAILED)
    return warnings


def collect_warnings(config) -> list:
    """The tap warnings for one collect run: each fixed string at most once."""
    try:
        return _check(config)
    except Exception:  # last resort: this feature must never cost a snapshot
        return [WARN_TAP_CHECK_FAILED]
