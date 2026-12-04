Verify command for every group: `/usr/bin/python3 -m unittest discover -s tests` on macOS (system Python 3.9), `python3 -m unittest discover -s tests` on Linux. All test fixtures are synthetic.

## 1. HUMAN: proposal review

Files: this change folder only. Acceptance: open questions answered. Verify: `openspec validate warn-missing-statusline-tap --strict`.

- [x] 1.1 HUMAN: answer the open questions in `design.md`; verify each answer is recorded there as `Decided:` and the validate command passes
- [x] 1.2 Update specs and these tasks for any answer that differs from the recommendation; verify with the validate command

## 2. Record, detection and collect warning

Files: `grid_fleet/tapwatch.py` (new), `grid_fleet/snapshot.py`, `tests/test_tapwatch.py` (new), `tests/test_collect.py`. Acceptance: every scenario in `specs/limits-capture/spec.md` has a passing test. Needs group 1.

- [x] 2.1 Add the record read/add/remove helpers (0600, atomic, unusable file counts as empty) without importing `install`; verify with unit tests for absent, empty, corrupt and unwritable record
- [x] 2.2 Add the read-only presence check (present, missing, check failed), including inline chaining; verify with a table test over direct, inline, indirect wrapper script (missing), replaced, absent statusLine, absent file, invalid JSON, non-regular file and unsplittable command
- [x] 2.3 Wire adoption, one-time inference and the two fixed warnings into `collect`; verify with the adoption, inference, multi-directory and timer-environment scenarios, and that a record write failure still exits 0
- [x] 2.4 Add the leak and read-only test: distinctive strings in the settings file and replacing command appear nowhere in snapshot, stdout or stderr, and the settings file's bytes and mtime are unchanged
- [x] 2.5 Verify the tap's import-set test still passes unchanged

## 3. Install and uninstall keep the record

Files: `grid_fleet/install.py`, `tests/test_install_statusline.py`. Acceptance: every scenario in `specs/install-timers/spec.md` has a passing test. Needs group 2.

- [x] 3.1 `install --statusline` adds the settings file after a successful write and on the "already wrapped" path, which includes an inline tap (`design.md` R9); verify with install, declined, already-wrapped (with and without a terminal), inline-tap, tap-in-script and change-needed-without-a-terminal tests
- [x] 3.2 Both uninstall forms forget the current settings file, including "stop watching" when nothing is restored (listed in the plan, TTY and `y` required); verify with the restore, lost-tap, inferred-only, declined, non-TTY, refused and never-installed tests
- [x] 3.3 Verify the existing install tests, including "Uninstall keeps the config keys", pass without weakening
- [x] 3.4 A record that cannot be written gives the fixed error and a non-zero exit, keeping any settings change (`design.md` R11); verify the install, already-wrapped without a terminal, restore and stop-watching tests

## 4. View line

Files: `grid_fleet/hub.py`, `grid_fleet/view.py`, `tests/test_hub.py`, `tests/test_view_render.py`. Acceptance: every scenario in `specs/hub-view-tui/spec.md` has a passing test. Needs group 1; uses the shared warning constant from group 2, or defines it if built first.

- [x] 4.1 Derive a per-host flag in the hub reader from an exact warning match, fresh hosts only; verify with non-list, hostile and stale snapshot tests
- [x] 4.2 Render the line under the host row; verify render tests at 60, 100 and 140 columns, ASCII, `NO_COLOR` and a truncated hosts table

## 5. Docs

Files: `README.md`, `CLAUDE.md`. Acceptance: docs match the built behaviour. Needs groups 2-4.

- [x] 5.1 README: describe the warning, the "stop watching" command, indirect-wrapper false positives, the limits of inferring earlier installs (`design.md` R2, R10), that `install --statusline` must not be re-run where the tap is hidden in a wrapper script (R9), the new local-only file under Privacy, and correct the statement that the view displays no warnings; verify each claim against the code
- [x] 5.2 CLAUDE.md: note that `collect` reads `statusLine.command` only and never writes settings; verify with a grep for statements the change makes stale

## 6. Gates

Files: none (reports only). Acceptance: both gates pass. Needs groups 2-5. Verify: the command above plus the checks below.

- [x] 6.1 Security review of the new settings read, warnings and record file; pass: GO with no path or command text reachable from a snapshot (round 2: PASS, no Critical/High/Medium)
- [x] 6.2 HUMAN: on a real machine, upgrade, replace the tap with a harmless command, wait one tick and check the hub shows the line; restore with `install --statusline` and check it clears; pass: both observed (run 2026-12-04 on a macOS spoke by Claude, the main session, at the maintainer's explicit request, not by a human; both observed; see `docs/spikes.md`)
