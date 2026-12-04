Verify command for every code group: `/usr/bin/python3 -m unittest discover -s tests` on macOS (system Python 3.9), `python3 -m unittest discover -s tests` on Linux. All test fixtures are synthetic. No code before group 1 is done: the answers are recorded and the maintainer said to proceed (2026-12-04); the HUMAN boxes are left for the maintainer.

## 1. HUMAN: proposal review

Files: this change folder only. Acceptance: open questions answered. Verify: `openspec validate keep-highest-limit-figure --strict`.

- [x] 1.1 HUMAN: answer the 10 open questions in `design.md`; record each answer under its R entry as `Decided:` (answered 2026-12-04, all recommendations accepted, and recorded)
- [x] 1.2 Update specs and these tasks for any answer that differs from the recommendation; verify with the validate command
- [x] 1.3 HUMAN: spike on reset times. On two hosts of one account, compare `resets_at` in `limits.json` for each window both hold for the same period. Pass: values identical. Fail: any difference, then reopen R10. A window that cannot be observed on two hosts is recorded as unverified (2026-12-04, run by Claude at the maintainer's request: weekly values identical on two hosts; five_hour unverified)
  - Checked without a second host (2026-12-04): see "Task 1.3" under R10 in `design.md`. The comparison itself is not done

## 2. Tap merge rule and collect reader

Files: `grid_fleet/limits.py`, `tests/test_limits.py`. Acceptance: every scenario in `specs/limits-capture/spec.md` has a passing test. Needs group 1.

- [x] 2.1 Write failing tests first: lower, equal and higher figure; each window separately; new reset time; expired payload window against an unexpired stored one; older file without window times; stored time later than now; carried window keeps its time; file-level `captured_at` is the newest window time
- [x] 2.2 Apply the merge rule and write per-window `captured_at`; verify the tests pass and update exact-content assertions that gain the new key, without weakening them
- [x] 2.3 Keep a valid per-window `captured_at` in the reader and drop an invalid one without dropping the window; verify with pass-through, older-file and hostile-value tests through `collect`
- [x] 2.4 Verify the tap's import-set test passes unchanged and re-run the latency scenario (50 invocations); pass: p95 added under 50 ms (2026-12-04, Linux, Python 3.12.3, idle: added p95 14.0-16.3 ms over two runs, 14.1-16.2 ms before the change; not run on the macOS reference machine or 3.9, and not under load)

## 3. Hub selection

Files: `grid_fleet/hub.py`, `tests/test_limits_view.py`, `tests/test_hub.py`. Acceptance: every scenario in `specs/hub-view-tui/spec.md` has a passing test. Needs group 1; independent of group 2.

- [x] 3.1 Write failing tests first for the new scenarios, using synthetic snapshots with and without per-window times
- [x] 3.2 Replace the "greatest `captured_at`" choice with the rule in `design.md` R3 and R5, and update the docstrings of `LimitWindow`, `_pick_window` and `build_limits`; verify the tests pass
- [x] 3.3 Rewrite existing tests that pin "newest capture beats a higher figure for the same reset time" (for example the fresh-host-beats-stale-host case); list each changed test in the PR (changed: `test_fresh_host_with_a_newer_capture_still_beats_a_stale_one` is now `test_stale_hosts_older_higher_figure_beats_a_fresh_hosts_newer_one`; `test_three_hosts_one_account_latest_capture_wins` is now `test_three_hosts_one_account_highest_figure_wins`)
- [x] 3.4 Verify hostile per-window values (text, boolean, negative, huge, future-dated) neither crash the view nor win

## 4. Docs

Files: `README.md`, `CLAUDE.md`. Acceptance: docs match the built behaviour. Needs groups 2 and 3.

- [x] 4.1 README: replace "newest capture per window" with the selection rule; describe `as of`, the per-window `captured_at` in `limits.json` and the snapshot, that one account label means one account, how to clear a stored figure and why it can return; verify each claim against the code
- [x] 4.2 CLAUDE.md: note the change and its status; verify with a grep for statements the change makes stale (done at merge)

## 5. Gates

Files: none (reports only). Acceptance: both gates pass. Needs groups 2-4. Verify: the command above plus the checks below.

- [x] 5.1 Independent QA (`grid-qa-engineer`) against both spec deltas, including old-spoke/new-hub and new-spoke/old-hub snapshots; pass: PASS verdict with no Critical or High finding
- [x] 5.2 HUMAN: on a real machine, with a throwaway state directory so no synthetic figure reaches the real hub, feed the tap a high then a lower figure for one reset time, collect, push to `local`, add a second synthetic host snapshot with a lower newer figure to that inbox and open `view`; pass: the high figure and its own age are shown (2026-12-04, run by Claude at the maintainer's request: passed; see `docs/spikes.md`)
- [x] 5.3 HUMAN: after updating the real hub and spokes, compare the strip with `/usage` once while at least one session is idle; pass: the strip is not below `/usage` beyond what the capture age explains (2026-12-04, maintainer: strip and `/usage` both 15%)
