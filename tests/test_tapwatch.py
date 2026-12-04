"""tapwatch.py (change `warn-missing-statusline-tap`, tasks 2.1 and 2.2): the record helpers
and the read-only presence check, including hostile files.

The collect-level scenarios are in test_collect.py, the install ones in
test_install_statusline.py. Everything lives in temp dirs and all content is synthetic;
nothing reads the real ~/.claude, config or state dir.
These are the author's own self-checks, not independent verification.
"""

import json
import os
import shlex
import shutil
import tempfile
import unittest
from unittest import mock

from grid_fleet import install, tapwatch

PY = "/opt/synth/bin/python3"
SCRIPT = "/srv/synth/grid-fleet/bin/grid-fleet"
WRAPPER = install.tap_command(PY, SCRIPT, "~/bin/synth-statusline.sh --compact")


def chained(inner, depth=1):
    """`inner` quoted as an argument of another command, `depth` times over."""
    for _ in range(depth):
        inner = "synth-hud --chain " + shlex.quote(inner)
    return inner


class TmpCase(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.mkdtemp(prefix="gf-tapwatch-")
        self.addCleanup(shutil.rmtree, self.work, True)
        self.state = os.path.join(self.work, "state")
        self.settings = os.path.join(self.work, "claude", "settings.json")
        os.makedirs(os.path.dirname(self.settings))

    def write(self, content, path=None):
        path = path or self.settings
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = content if isinstance(content, bytes) else content.encode("utf-8")
        with open(path, "wb") as fh:
            fh.write(data)
        return path

    def with_command(self, command):
        return self.write(json.dumps({"statusLine": {"type": "command", "command": command}}))

    def record_file(self):
        return tapwatch.record_path(self.state)

    def record_json(self):
        with open(self.record_file()) as fh:
            return json.load(fh)


class TestCommandHasTap(unittest.TestCase):
    def test_present(self):
        for command in (
                WRAPPER,
                install.tap_command(PY, SCRIPT, None),
                install.tap_command("/p y/python3", "/a b/bin/grid-fleet", "x"),
                "grid-fleet tap -- x",
                "env A=1 " + WRAPPER,
                "echo hi; " + WRAPPER,
                chained(WRAPPER),
                chained(WRAPPER, 3),
                "sh -c " + shlex.quote("input=$(cat); echo \"$input\" | " + WRAPPER),
        ):
            self.assertTrue(tapwatch.command_has_tap(command), command)

    def test_absent(self):
        for command in (
                "", "~/bin/synth-statusline.sh", "/synth/wrapper.sh --chain-file /synth/old",
                "grid-fleet tap", "grid-fleet collect tap -- x", "grid-fleet tap x --",
                "python3 /x/grid-fleet-notes tap -- x", "tap -- x",
                "echo 'unbalanced grid-fleet tap -- x",  # cannot be split
                chained(WRAPPER, tapwatch.MAX_DEPTH),  # nested past the fixed depth
        ):
            self.assertFalse(tapwatch.command_has_tap(command), command[:200])

    def test_operators_and_redirects_glued_to_the_call(self):
        bare = install.tap_command(PY, SCRIPT, None)
        for command in (
                bare + "; true", bare + ";true", bare + "|y", bare + ">/dev/null",
                bare + "<in", bare + "&&true", bare + "||true", bare + "&",
                "(" + bare + ")", "( " + bare + ")", "x;grid-fleet tap --", "x|grid-fleet tap --",
                "x&&grid-fleet tap --", "(grid-fleet tap --)", "x\ngrid-fleet tap --",
                "input=$(grid-fleet tap --)", "echo \"$(grid-fleet tap --)\"",
                "x=`grid-fleet tap --`", "echo \"`grid-fleet tap --`\"",
                PY + " " + SCRIPT + " tap \\\n--",  # a line continuation
                "sh -c " + shlex.quote("x;grid-fleet tap --;y"),
        ):
            self.assertTrue(tapwatch.command_has_tap(command), command)

    def test_an_operator_or_newline_inside_the_call_breaks_it(self):
        for command in ("grid-fleet tap;--", "grid-fleet;tap --", "grid-fleet tap\n--",
                        "grid-fleet | tap --", "grid-fleet tap --2>/dev/null",
                        "grid-fleet tap '--;'"):
            self.assertFalse(tapwatch.command_has_tap(command), command)

    def test_text_after_a_shell_comment_does_not_count(self):
        bare = install.tap_command(PY, SCRIPT, None)
        for command in (
                "other-hook # /x/grid-fleet tap --", "# " + bare, "other-hook\t#" + bare,
                "x;# " + bare, "x|#" + bare, "(x)#" + bare, "x\n# " + bare,
                "sh -c " + shlex.quote("other-hook # " + bare),  # at each quoting level
                chained("other-hook # " + bare, 2),
                "other-hook # " + shlex.quote(bare),
        ):
            self.assertFalse(tapwatch.command_has_tap(command), command)

    def test_a_hash_that_starts_no_comment_does_not_cut(self):
        bare = install.tap_command(PY, SCRIPT, None)
        for command in (
                "hook --tag=a#1 " + bare, "hook a#; " + bare, "echo $#; " + bare,
                "echo ${v#x}; " + bare, "echo '#' ; " + bare, "echo \"a # b\"; " + bare,
                "echo \\#; " + bare, "x ''# ; " + bare,
                "# a comment that doesn't close its quote\n" + bare,  # ends at the newline
                bare + " # it's the tap",
        ):
            self.assertTrue(tapwatch.command_has_tap(command), command)

    def test_the_check_is_textual_so_mentions_still_count(self):
        # Accepted (design.md R3): nothing is executed, so these cannot be told apart.
        bare = install.tap_command(PY, SCRIPT, None)
        for command in ("echo " + bare, "false || " + bare,
                        "synth-notify " + shlex.quote("please run grid-fleet tap -- again")):
            self.assertTrue(tapwatch.command_has_tap(command), command)

    def test_quoting_that_does_not_close_cannot_be_split(self):
        for command in ("grid-fleet tap -- 'x", "grid-fleet tap -- \"x", "grid-fleet tap -- x\\",
                        "grid-fleet tap -- \"x\\\""):
            self.assertFalse(tapwatch.command_has_tap(command), command)

    def test_double_quote_escapes_follow_the_shell(self):
        inner = "sh -c \"a \\\"b\\\" \\$HOME; /x/grid-fleet tap --\""
        self.assertTrue(tapwatch.command_has_tap(inner))
        # A backslash before an ordinary character stays (it is not an escape there).
        self.assertEqual(tapwatch._tokens("\"a\\b\" 'c\\d' e\\f"), ["a\\b", "c\\d", "ef"])

    def test_an_unsplittable_inner_word_does_not_hide_a_later_one(self):
        command = "synth-hud \"it's broken grid-fleet\" " + shlex.quote(WRAPPER)
        self.assertTrue(tapwatch.command_has_tap(command))


class TestProbe(TmpCase):
    """Task 2.2: the table over present / missing / check failed."""

    def test_command_forms(self):
        table = (
            (WRAPPER, tapwatch.PRESENT),
            (chained(WRAPPER), tapwatch.PRESENT),
            ("/synth/wrapper-that-calls-the-tap.sh", tapwatch.MISSING),  # not followed
            ("~/bin/other-tool-hook.sh", tapwatch.MISSING),
            ("echo 'unbalanced", tapwatch.MISSING),
            ("x" * (tapwatch.MAX_COMMAND_CHARS + 1), tapwatch.MISSING),  # no name at all
            ("grid-fleet " + "x" * tapwatch.MAX_COMMAND_CHARS, tapwatch.FAILED),
        )
        for command, want in table:
            self.with_command(command)
            self.assertEqual(tapwatch.probe(self.settings), want, command[:80])

    def test_absent_statusline_or_command_is_missing(self):
        for body in ({}, {"statusLine": None}, {"statusLine": "text"}, {"statusLine": []},
                     {"statusLine": {}}, {"statusLine": {"command": 7}},
                     {"statusLine": {"command": None}}):
            self.write(json.dumps(body))
            self.assertEqual(tapwatch.probe(self.settings), tapwatch.MISSING, body)

    def test_absent_file_is_missing(self):
        self.assertEqual(tapwatch.probe(self.settings), tapwatch.MISSING)
        self.assertEqual(tapwatch.probe(os.path.join(self.work, "gone", "s.json")),
                         tapwatch.MISSING)
        blocker = self.write("x", os.path.join(self.work, "a-file"))
        self.assertEqual(tapwatch.probe(os.path.join(blocker, "s.json")), tapwatch.MISSING)

    def test_unparseable_content_is_check_failed(self):
        for content in (b"{broken", b"", b"[1, 2]", b"null", b'"text"', b"\xff\xfe{}",
                        b"[" * 500000, b'{"a":' * 150000):
            self.write(content)
            self.assertEqual(tapwatch.probe(self.settings), tapwatch.FAILED, content[:20])

    def test_oversize_file_is_check_failed_and_exactly_at_the_cap_is_read(self):
        body = json.dumps({"statusLine": {"command": WRAPPER}}).encode()
        self.write(body + b" " * (tapwatch.MAX_SETTINGS_BYTES - len(body)))
        self.assertEqual(tapwatch.probe(self.settings), tapwatch.PRESENT)
        self.write(body + b" " * (tapwatch.MAX_SETTINGS_BYTES - len(body) + 1))
        self.assertEqual(tapwatch.probe(self.settings), tapwatch.FAILED)

    def test_huge_numbers_elsewhere_in_the_file_are_ignored(self):
        self.write('{"n": %s, "f": 1e999999, "statusLine": {"command": %s}}'
                   % ("9" * 900000, json.dumps(WRAPPER)))
        self.assertEqual(tapwatch.probe(self.settings), tapwatch.PRESENT)

    def test_non_regular_files_are_check_failed_without_hanging(self):
        os.mkfifo(self.settings)  # opening a FIFO the naive way would block for ever
        self.assertEqual(tapwatch.probe(self.settings), tapwatch.FAILED)
        os.remove(self.settings)
        os.mkdir(self.settings)
        self.assertEqual(tapwatch.probe(self.settings), tapwatch.FAILED)
        os.rmdir(self.settings)
        os.symlink("/dev/zero", self.settings)
        self.assertEqual(tapwatch.probe(self.settings), tapwatch.FAILED)
        os.remove(self.settings)
        os.symlink(self.settings, self.settings)  # a symlink loop
        self.assertEqual(tapwatch.probe(self.settings), tapwatch.FAILED)

    def test_symlinked_settings_file_is_followed(self):
        target = self.write(json.dumps({"statusLine": {"command": WRAPPER}}),
                            os.path.join(self.work, "dotfiles", "s.json"))
        os.symlink(target, self.settings)
        self.assertEqual(tapwatch.probe(self.settings), tapwatch.PRESENT)

    @unittest.skipIf(os.geteuid() == 0, "root reads anything")
    def test_unreadable_file_is_check_failed(self):
        self.with_command(WRAPPER)
        os.chmod(self.settings, 0)
        self.assertEqual(tapwatch.probe(self.settings), tapwatch.FAILED)

    def test_unusable_paths_are_check_failed(self):
        for path in ("/synth/\0nul", "/synth/\ud800surrogate"):
            self.assertEqual(tapwatch.probe(path), tapwatch.FAILED, repr(path))


class TestRecord(TmpCase):
    """Task 2.1: absent, empty, corrupt and unwritable record."""

    def test_absent(self):
        self.assertEqual(tapwatch.read_record(self.state), (tapwatch.ABSENT, []))
        self.assertFalse(os.path.exists(self.state))  # reading creates nothing

    def test_add_writes_schema_1_mode_0600_with_absolute_paths_and_no_duplicates(self):
        tapwatch.add(self.state, self.settings)
        tapwatch.add(self.state, self.settings)
        self.assertEqual(self.record_json(), {"schema": 1, "settings": [self.settings]})
        self.assertEqual(os.stat(self.record_file()).st_mode & 0o777, 0o600)
        self.assertEqual(os.listdir(self.state), [tapwatch.RECORD_FILE])  # no temp left
        tapwatch.add(self.state, "relative/settings.json")
        self.assertTrue(all(os.path.isabs(p) for p in self.record_json()["settings"]))

    def test_remove_keeps_the_others_and_leaves_an_empty_record(self):
        other = os.path.join(self.work, "other", "settings.json")
        tapwatch.add(self.state, self.settings)
        tapwatch.add(self.state, other)
        tapwatch.remove(self.state, self.settings)
        self.assertEqual(self.record_json()["settings"], [other])
        tapwatch.remove(self.state, other)
        self.assertEqual(tapwatch.read_record(self.state), (tapwatch.OK, []))

    def test_remove_creates_an_empty_record_when_there_was_none(self):
        tapwatch.remove(self.state, self.settings)
        self.assertEqual(self.record_json(), {"schema": 1, "settings": []})

    def test_unusable_record_counts_as_empty_and_is_rewritten_by_add(self):
        for content in (b"{broken", b"", b"[]", b'{"schema": 2, "settings": []}',
                        b'{"schema": true, "settings": []}', b'{"settings": []}',
                        b'{"schema": 1, "settings": "x"}', b"[" * 60000,
                        b" " * (tapwatch.MAX_RECORD_BYTES + 1), b"\xff"):
            self.write(content, self.record_file())
            self.assertEqual(tapwatch.read_record(self.state), (tapwatch.UNUSABLE, []),
                             content[:30])
            tapwatch.add(self.state, self.settings)
            self.assertEqual(tapwatch.read_record(self.state), (tapwatch.OK, [self.settings]))

    def test_bad_entries_are_dropped(self):
        self.write(json.dumps({"schema": 1, "settings": [
            1, None, ["x"], "relative.json", "/synth/\0x", self.settings, self.settings]}),
            self.record_file())
        self.assertEqual(tapwatch.read_record(self.state), (tapwatch.OK, [self.settings]))

    def test_non_regular_record_is_unusable_without_hanging(self):
        os.makedirs(self.state)
        os.mkfifo(self.record_file())
        self.assertEqual(tapwatch.read_record(self.state).state, tapwatch.UNUSABLE)
        os.remove(self.record_file())
        os.symlink(os.path.join(self.work, "nowhere"), self.record_file())  # dangling
        self.assertEqual(tapwatch.read_record(self.state).state, tapwatch.UNUSABLE)

    def test_unwritable_record_raises_oserror(self):
        os.makedirs(self.record_file())  # a directory where the record should be
        with self.assertRaises(OSError):
            tapwatch.add(self.state, self.settings)
        with self.assertRaises(OSError):
            tapwatch.remove(self.state, self.settings)
        self.assertEqual(os.listdir(self.state), [tapwatch.RECORD_FILE])  # no temp left

    def test_no_state_directory_never_falls_back_to_the_cwd(self):
        with self.assertRaises(OSError):
            tapwatch.add("", self.settings)

    def test_nothing_to_write_is_not_a_failure(self):
        tapwatch.add(self.state, self.settings)
        with mock.patch.object(tapwatch, "atomic_write_json", side_effect=OSError("synthetic")):
            tapwatch.add(self.state, self.settings)  # already there
            tapwatch.remove(self.state, "/synth/not-recorded")  # already absent

    def test_is_watched(self):
        self.assertFalse(tapwatch.is_watched(self.state, self.settings, None))
        self.assertFalse(tapwatch.is_watched(self.state, self.settings, ""))
        self.assertTrue(tapwatch.is_watched(self.state, self.settings, "echo old"))
        tapwatch.remove(self.state, self.settings)  # an empty record ends inference
        self.assertFalse(tapwatch.is_watched(self.state, self.settings, "echo old"))
        tapwatch.add(self.state, self.settings)
        self.assertTrue(tapwatch.is_watched(self.state, self.settings, None))


if __name__ == "__main__":
    unittest.main()
