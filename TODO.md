# TODO

## State

Status at `fa171a2` on `main`. The repo is public. Change `fleet-tracer-bullet` is archived (2026-11-05). Suite at that commit: 761 tests OK, 1 skipped (a version-dependent guard test, by design), on `/usr/bin/python3` 3.9.6 (run 2026-11-05). The 722 count at `8421f00` was also seen on Homebrew Python 3.14; the 761 run was 3.9 only.

- [x] Scaffold repo, OpenSpec init
- [x] Change `fleet-tracer-bullet` drafted and approved (proposal, design, specs, tasks)
- [x] Groups 1-8 built and independently QA'd (`grid-qa-engineer`): tracer bullet, leaderboard and sparkline (6), limits tap, hub aggregation and view (7), timers and `install --statusline` (8)
- [x] Security review (`grid-security-reviewer`): GO to flip public after the doc items. Code findings S3 (unique remote tmp), S4 (backup and dir modes), S5 (hub caps), S6 (ssh hardening, alias charset), S8 (chunked transcript reads) fixed and merged. Doc items done: trust model and custom agent names in the README.
- [x] Real multi-host bring-up: six machines all report to the hub (3.4 ticked, see `docs/spikes.md`)
- [x] Group 5 (5.1, 5.2) ticked on the maintainer's sign-off
- [x] Spikes 2.1 (incl. `CLAUDE_CONFIG_DIR` sub-check), 2.8, 7.1 (pass) and 7.2 (synthetic and real) done, recorded in `docs/spikes.md`
- [x] Repo is public (`oneafrikan/grid-fleet`, flipped by the maintainer 2026-11-05) and `main` is pushed
- [x] Stale hosts' limits are included in the limits strip (merged)
- [x] `install` writes `interval_s`, `hub` and `account` to the config; `--apply` refuses with no hub (merged)
- [x] Group 6 QA leftovers closed: full-label agent aggregation, test gaps M13, H17, H18, V04, V12
- [x] 9.1 README ticked: checked against `--help`, `install` plan mode and the code at `8a680a0`
- [x] 8.5 done 2026-11-05: install plan, `--apply` and `--statusline` on one laptop, then timers on all six machines; the hub view shows `6 of 6 hosts fresh` (see `docs/spikes.md`)
- [x] 7.2 real observation done 2026-11-05: first real payload had `seven_day` only (13%), no `five_hour`; matches the spec
- [x] Installer polish landed (commit `a5e3ade` and neighbours): `install` warns, in plan and apply, when `claude` is not on the `PATH` it records (follow-up 8); `--help` description fixed; hub value capped at 255 characters; QA test gaps closed
- [x] 4.5 done 2026-11-05: the maintainer reviewed the hub view in a real terminal (6 of 6 hosts, limits strip, sparkline, leaderboard); colours and resize behaviour fine as is
- [x] 9.3 public-readiness gate passed 2026-11-05: grep of the tracked tree and of every added line in the full git history found no machine names, hostnames, usernames, emails or home paths (benign hits only, see `tasks.md`); security review GO; repo flipped public
- [x] 9.2 the-grid pointer (done 2026-11-05: pushed to the-grid main as 8028bb6, README `## Docs` section)
- [x] Push retry merged (`2cc9a52`): `push` retries transient ssh transport failures within one tick (up to 3 attempts, 5 s then 15 s apart; only ssh exit 255 or the 60 s backstop timeout; see README). Independent QA of the retry is in progress.
- [x] Hub tunnel fixed 2026-11-05 (maintainer, on the hub: `protocol: http2` in the tunnel config, then a service restart). About 1 in 4 spoke connections had been failing; afterwards 12 of 12 test connections succeeded and all six hosts were fresh. Infrastructure, not a grid-fleet bug; record in `docs/spikes.md`.
- [x] 9.4 done 2026-11-05: `openspec archive fleet-tracer-bullet` ran; the five specs are now in `openspec/specs/` and the change is under `openspec/changes/archive/2026-11-05-fleet-tracer-bullet/`. The tested list holds 2.1.304, 2.1.305, 2.1.311 and 2.1.318.
- [ ] 8.1 PARKED (maintainer, 2026-11-05): timers across sleep and reboot; the maintainer will run it when they next travel with a laptop and report back. Left unticked in the archived `tasks.md`.
- [ ] 2.2 DROPPED (maintainer, 2026-11-05): a real `waiting` row is not worth doing, current evidence is enough. Not verified; left unticked in the archived `tasks.md`.
- [ ] Gates pending: QA of the push retry (in progress)
- [x] Change `warn-missing-statusline-tap` (archived 2026-12-04, maintainer sign-off; follow-ups 53, 55 and 56 left for later): groups 1-5 built (author's own tests). 871 tests OK (1 skipped) on macOS system Python 3.9.6 at `76960e4`. 6.1 security review done (round 2: PASS, no Critical/High/Medium). 6.2 real-machine check done 2026-12-04, run by Claude (the main session) at the maintainer's explicit request although marked HUMAN (see `docs/spikes.md`). Follow-up 50, which blocked the archive, is fixed together with 49. First review of that fix at `a6c1948`: QA BLOCK, security PASS with two Lows. After the fix round: QA PASS and security PASS at `853fb55`; 901 tests OK (1 skipped) on Linux and on macOS Python 3.9.6 (QA's runs).
- [x] Change `keep-highest-limit-figure` (merged and archived 2026-12-04): a stale lower limits figure no longer replaces a higher one for the same reset time, on one host (tap) or across hosts (hub). Decisions R1-R10 in its `design.md`. Independent QA PASS: 952 tests OK (1 skipped) on Linux and on macOS Python 3.9.6; tap added p95 25.7 ms on macOS, 15.8 ms on Linux (50 ms bound). Real-machine checks done (`docs/spikes.md`); `five_hour` reset times unverified.
- [x] Change `taller-token-chart` (merged and archived 2026-12-04): the token chart fills the panel height. Independent QA PASS. Looked at in a real terminal by the maintainer.

## How to run it

- Local try-out: `scripts/try-local.sh [--no-view]` (throwaway state dir; collect twice, push to hub `local`, view; cleans up after itself).
- Tests: `/usr/bin/python3 -m unittest discover -s tests` on macOS (system 3.9); `python3 -m unittest discover -s tests` on Linux.
- Commands (`bin/grid-fleet --help`): `collect` writes the local snapshot, `push` delivers it to the hub, `view` is the dashboard (run on the hub). `install --hub <hub-alias> --interval 600` prints the plan (config block and timer files) by default; `--apply`, `--statusline` and `--uninstall` need a TTY and a `y` (see README).
- Config: `~/.config/grid-fleet/config.json`, JSON, e.g. `{"schema":1,"host_name":"<name>","hub":"local"}`. `install --apply` writes `interval_s`, `hub` and `account` into it. Override the path with `GRID_FLEET_CONFIG`; the other `GRID_FLEET_*` overrides are listed in `grid_fleet/config.py`.
- Hub mode: `"hub": "local"` copies into the local inbox (no ssh; use on the hub itself); any other value is an ssh alias, used with `BatchMode`.

## Next steps (in order)

1. Land the independent QA verdict on the push retry (in progress), then act on any findings.
2. PARKED: 8.1 timers across sleep and reboot (runbook below; the maintainer runs it on their next laptop trip and reports back).
3. Follow-ups 36-43 and similar small known issues are PARKED until they bite; decide follow-up 36 (`GRID_FLEET_CLAUDE_BIN` is not recorded in the timer unit) if it does.
4. New work starts a new OpenSpec change; `fleet-tracer-bullet` is archived.

Standing rules:

- Read `CLAUDE.md`, then the five `openspec/specs/*/spec.md`, before coding. The archived change (`openspec/changes/archive/2026-11-05-fleet-tracer-bullet/`, design and tasks) is history.
- Keep `docs/spikes.md` current with spike results (numbers only, no hostnames).

## Maintainer decisions (DECIDED and implemented)

- A. Stale hosts' limits: DECIDED and DONE. Stale hosts' limits are included in the limits strip (`build_limits` in `grid_fleet/hub.py`). Totals, leaderboard and sparkline still exclude stale hosts.
- B. Installer config: DECIDED and DONE (independently QA'd). `install` writes `interval_s`, `hub` and `account` to the config, and `--apply` refuses with no hub (`grid_fleet/install.py`).

## HUMAN-only tasks

- 8.1 timers across sleep (macOS and Linux), see below. PARKED until the maintainer next travels with a laptop.
- 2.2 capture a real `waiting` row: DROPPED (maintainer, 2026-11-05); the note below is kept for the record. To redo it: trigger a permission prompt in a throwaway interactive session, run `claude agents --json` read-only, record the row's keys (not values) and the wall time in `docs/spikes.md`.
  - Attempted 2026-11-05: the maintainer's Claude Code session auto-allowed the file write, so no prompt appeared and no `waiting` row was captured.
  - Dropped as not worth doing. It would need a trigger that always prompts, for example a different permission mode.

Done and removed from this list: 9.4 archive (2026-11-05), 2.1 `CLAUDE_CONFIG_DIR` sub-check, 2.8 timing, Group 5 checkpoint, 7.2 real observation and 8.5 (all 2026-11-05), 4.5 colours and resize check, 9.3 public-readiness gate and the public flip (both 2026-11-05).

## 6.2 runbook: missing statusLine tap (HUMAN, `warn-missing-statusline-tap`, done 2026-12-04, run by Claude, the main session, at the maintainer's explicit request)

Pass: the line is seen on the hub, and is seen to clear. Run after 6.1 is GO and the change is on `main`.

Before you start:

- Pick a spoke with the timer installed and a plain tap: `statusLine.command` starts with `<python> <clone>/bin/grid-fleet tap --`. Do NOT use a machine where the tap is hidden in a wrapper script.
- Run every command from the clone: `cd <clone>` (for example `cd ~/.grid-fleet`).
- Set the paths for this shell:
  - `S="${GRID_FLEET_CLAUDE_DIR:-${CLAUDE_CONFIG_DIR:-$HOME/.claude}}/settings.json"`
  - `C="${GRID_FLEET_CONFIG:-${XDG_CONFIG_HOME:-$HOME/.config}/grid-fleet/config.json}"`
  - `D="${GRID_FLEET_STATE_DIR:-${XDG_STATE_HOME:-$HOME/.local/state}/grid-fleet}"`
- `ls "$S".6-2-backup-*`: should find nothing. A file there is left from an unfinished run: restore from the oldest one first (step h, with `SB` and `CB` set to that run's files).
- On macOS use `/usr/bin/python3` for every `bin/grid-fleet` command below.
- `settings.json` can hold secrets: the backups made here do too. Delete them at the end.
- Never paste `diff` output or file contents into a report, issue or commit: they can hold secrets. Report pass/fail per step only.

a. Upgrade the clone on the spoke and on the hub (`git pull` in each). No re-install, new dependency or config change.
   - Quit (`q`) and restart any `grid-fleet view` that is already running: it keeps running the old code.
   - First tick after the upgrade writes `$D/statusline-taps.json`. It may warn on any host whose tap is already gone.
b. Wait one tick (`interval_s`, default 600 s).
   - `cat "$D/statusline-taps.json"`: lists `$S`.
   - `grep -c 'statusLine tap' "$D/snapshot.json"`: prints `0`.
   - Hub, `grid-fleet view`: the host is fresh, with no `statusLine tap missing` line.
c. Back up both files under names that a repeat run cannot overwrite:
   - `T=$(date -u +%Y%m%dT%H%M%SZ); SB="$S.6-2-backup-$T"; CB="$C.6-2-backup-$T"`
   - `cp -p "$S" "$SB" && cp -p "$C" "$CB" && ls "$SB" "$CB"`
d. Manual edit: open `$S` in an editor and change ONLY the value of `statusLine.command` to `echo tap-test`. Save.
   - `python3 -m json.tool "$S" > /dev/null && echo valid`: prints `valid`.
e. Wait one tick. Do not run anything by hand.
   - `grep -c 'statusLine tap missing' "$D/snapshot.json"`: prints `1`.
   - Hub: `statusLine tap missing` under this host's row and under no other healthy host.
   - `$S` still says `echo tap-test`: nothing repaired it.
f. `bin/grid-fleet install --statusline`: the diff shows before `echo tap-test`, after the tap wrapping it. Type `y`.
g. Wait one tick.
   - `grep -c 'statusLine tap' "$D/snapshot.json"`: prints `0`.
   - Hub: the line is gone.
h. Restore (step f, if you ran it, wrapped the test command and saved it in the config as `statusline_original`):
   - `diff "$SB" "$S"`. No output: nothing to copy. If `statusLine.command` is the only difference: `cp -p "$SB" "$S"`. If anything else changed meanwhile, copy only the `statusLine.command` value from the backup by hand.
   - `diff "$CB" "$C"`. No output: nothing to copy. If `statusline_original` is the only difference: `cp -p "$CB" "$C"`. Otherwise restore only that key by hand.
   - `bin/grid-fleet install --statusline`: reports `already wrapped` and asks nothing. If it shows a diff instead, answer `n`: `$S` is not restored yet.
   - `date +%s`: note the number.
i. Wait for a snapshot taken after the restore, so that an old one from step g cannot pass:
   - `python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["collected_at"])' "$D/snapshot.json"`: repeat until it is larger than the number noted in h.
   - Then `grep -c 'statusLine tap' "$D/snapshot.json"` prints `0`, and the hub shows no line.
j. Once `$S` and `$C` are confirmed restored, delete `"$SB"`, `"$CB"` and, if you ran f, the `settings.json.grid-fleet-backup-<time>` file whose path f printed.

If anything differs from an expected line:

- Before step c: stop and record what you saw. Only the upgrade has happened, so there is nothing to restore or delete.
- From step c on: do h, i and j (restore, check, remove the backups), then record what you saw. Keep the backups only for as long as the restore is not confirmed.

Report the result; tick 6.2 in the change's `tasks.md` only if both observations (e and g) happened.

## 8.5 runbook (HUMAN, done 2026-11-05; kept for onboarding new machines)

Placeholders: `<hub-alias>` is the ssh alias of the hub from the spoke's `~/.ssh/config` (or `local` on the hub itself). `<state_dir>` defaults to `~/.local/state/grid-fleet`. Unit names below are from `grid_fleet/install.py`.

Before you start:

- macOS: run the installer with `/usr/bin/python3` (for example `/usr/bin/python3 bin/grid-fleet install ...`). The unit records the interpreter that ran it. Homebrew Python would record a Homebrew path that can vanish on a version bump.
- Over ssh: put the directory containing `claude` on `PATH` for the install command, for example `PATH=$HOME/.local/bin:$PATH`. The unit records the install-time `PATH`; if `claude` is missing from it, every tick reports `sessions: null` (this happened once, see follow-up 8).

a. On the machine to onboard, print the plan:
   - `bin/grid-fleet install --hub <hub-alias> --interval 600`
   - Review the `config:` block (the before and after of `interval_s`, `hub`, `account`) and the timer plan (interpreter, script, `PATH`, files, commands). Nothing changes yet.
b. Install the timer:
   - `bin/grid-fleet install --hub <hub-alias> --interval 600 --apply`, then type `y`. It writes the config first, then loads the timer.
   - macOS: `launchctl print gui/$(id -u)/io.grid-fleet.timer`. The tick log is `<state_dir>/timer.log`.
   - Linux: `systemctl --user list-timers grid-fleet.timer` and `journalctl --user -u grid-fleet`. Always-on or headless Linux host: the maintainer runs `loginctl enable-linger $USER` (install only prints the note; the timer does not run while logged out without it).
   - Run `bin/grid-fleet view` on the hub and wait one tick (macOS runs once at load, Linux about 30 s after the timer starts, then every interval). Confirm the host's age drops below the interval.
c. Capture limits:
   - In a REAL terminal: `bin/grid-fleet install --statusline`. Read the exact before and after of `statusLine.command`, then type `y`.
   - Start a new Claude Code session and confirm the statusLine looks unchanged.
   - After the session's first response: `cat <state_dir>/limits.json` shows percentages. Before the first response the file may not exist. A payload can carry only one window, and then the file holds only that window (the real 7.2 observation: `seven_day` only).
d. Roll back:
   - Timers: `bin/grid-fleet install --uninstall` (the config keys `interval_s`, `hub`, `account` stay).
   - StatusLine only: `bin/grid-fleet install --statusline --uninstall`.
   - Backups of the settings file sit next to it as `settings.json.grid-fleet-backup-<UTC time>` (for example `settings.json.grid-fleet-backup-20261104T101530Z`), in `~/.claude/` or `$CLAUDE_CONFIG_DIR/`. They are never pruned and can hold secrets: delete them once you are happy.

## 8.1 sleep spike (HUMAN, PARKED)

Parked by the maintainer 2026-11-05: to be run on the next laptop trip, result reported back.

- macOS: load a throwaway launchd agent with a 60 s `StartInterval` that appends timestamps to a temp log, sleep the laptop for 3+ minutes, wake it, read the log for a run within one interval of wake.
- Linux: a transient `systemd-run --user --on-unit-active=60 ...` timer, then reboot with and without linger and check that a run occurs.
- Why: laptops sleep; the timers must fire after wake or the host goes grey `unknown` on the hub.

## Known limits / follow-ups (1-16 from QA of groups 1-4, 17-25 from the README unit, 26-32 later, 33-34 from the final docs pass, 35 from the 8.5 rollout, 36 from the installer polish, 37-38 from the push-retry and tunnel incident, 39 from the idle column, 40-43 from QA of the push retry; none blocking; 36-43 and similar small known issues are PARKED until they bite, kept listed for the record)

1. A stored snapshot's `host` is not re-checked against config after a `host_name` rename within `interval_s`; the old `host` is delivered under the new filename (the view uses the filename, so no visible effect).
2. FIXED (S5): the hub clamps a snapshot's `interval_s` to 3600 (`MAX_INTERVAL_S` in `grid_fleet/hub.py`), so a host claiming a huge interval goes stale.
3. FIXED (S3): the remote tmp file is unique per push (`.<host>.json.$$.tmp`) and removed on exit. Residual: see follow-up 28.
4. The hub inbox path is derived from `XDG_STATE_HOME`/`$HOME` in the ssh non-interactive shell, while `view` uses `GRID_FLEET_STATE_DIR`/interactive XDG; push and view can disagree if the hub sets them differently.
5. FIXED (S6): the hub alias is limited to `[A-Za-z0-9._@:-]` with no leading `-`, and `push` passes `-o ClearAllForwardings=yes` and `--` before the alias (`grid_fleet/push.py`).
6. `tests/test_guard.py` scans `grid_fleet/` only, not `bin/grid-fleet`, and checks only `match`, `X | Y` annotations and imports.
7. The upload completeness check catches truncation, not every short stream that ends in a newline (tool-written snapshots are one line plus a newline, so the known gap cannot occur for them).
8. `claude` is not on the non-interactive ssh PATH on hosts that install it in `~/.local/bin`, so `sessions` is null with warning `claude agents unavailable`. BIT US ONCE at 8.5: a macOS timer installed over ssh recorded a PATH without `claude`, every tick reported `sessions: null`, and reinstalling with the directory on PATH fixed it. The installer (8.2) records the install-time PATH in the unit. An install-time warning (plan and apply) when `claude` is not on the recorded PATH has landed (`a5e3ade`). Config has no `claude` path key; only `GRID_FLEET_CLAUDE_BIN` or PATH can fix it (see follow-up 36).
9. DONE: the tested list holds 2.1.304, 2.1.305, 2.1.311 and 2.1.318 (verified on real hosts 2026-11-05); other versions warn. The change is archived (9.4).
10. DONE: all six machines are onboarded as spokes. Per-host config lives outside the repo on each machine by design; do not record host details here.
11. DONE: security review gate (`grid-security-reviewer`): GO to flip public after the doc items, which are done.
12. DONE: QA re-gate (`grid-qa-engineer`) after Groups 6-8: PASS.
13. 8.3 `install --statusline` depended on the Group 7 tap (7.3), so Group 8 was split: timers first, statusLine after Group 7. Both are built.
14. A bad `GRID_FLEET_NOW` makes `collect` print a traceback (`ConfigError` uncaught); decide whether to handle it.
15. One test is skipped per run, by design: the guard tests skip on the Python version that cannot exercise them (`test_match_detected`: "match is a SyntaxError on 3.9"; `test_match_unparseable_on_39_is_reported`: "parses on this Python" on 3.10+). Seen on 3.9 and 3.14; 3.12 not run here.
16. Without an installed timer, every host goes grey `unknown` about 2 x interval after its last manual push. Expected, not a bug. The timers are built (8.2) and verified on real machines at 8.5 (six of six fresh), but not yet across sleep or reboot (8.1).
17. A restricted receiver (`grid-fleet receive --host NAME`) could back per-spoke forced-command ssh keys, so a spoke can only write its own row. Decided: not in v1; the README Security model documents the trust assumption instead.
18. Custom agent type names are sent to the hub as written. Decided: document it (README Privacy), do not filter.
19. A subagent whose meta file says `agentType` `main` or `unknown` merges into the `main` or `unknown` leaderboard bucket.
20. Hub account labels are cut to 32 ASCII characters, so near-identical long labels can merge into one limits block. `install --account` refuses labels the hub would rewrite; a hand-edited config can still hold one.
21. No warning when `limits.json` is corrupt or unreadable: `limits` is `null` and the view shows `unknown`. Consider a `limits file unreadable` warning.
22. FIXED (change `keep-highest-limit-figure`): limits carried one `captured_at` for both windows, so the capture age could understate the age of a window that was absent from the latest payload. Each window now has its own `captured_at`. An older hub, and a spoke not yet updated, behave as before.
23. The `.claude/` OpenSpec scaffold exists in git history (commit "openspec init"). Kept (maintainer decision); it is gitignored and untracked now.
24. `settings.json` backups from `install --statusline` and `--uninstall` accumulate unpruned next to the file. They can hold secrets (README Security model). S4: their mode is the original's mode capped at 0600.
25. The tap applies no timeout to the original statusLine command, by design: a hung original hangs the statusLine exactly as it would without the tap.
26. Shell-dialect risk: the wrapper runs the original under `/bin/sh -c`. The Claude Code statusLine docs say the command "runs in a shell" without naming which, and `grid_fleet/install.py` assumes `/bin/sh` (a code comment, not a documented fact). A bash-only original (for example `[[ ]]`) may behave differently under dash. Possible mitigation: run the original under `$SHELL`. The exact wrapped command is shown in the diff at 8.5, so check it there.
27. DONE: Group 6 QA leftovers:
    - The hub now aggregates agent types on the full cleaned label (64-character cap, `AGENT_TYPE_MAX` in `grid_fleet/hub.py`); the view clips for display. See follow-up 33.
    - Test gaps closed: future-dated hour events in `by_day` (M13), per-host agent-row and by_day-row caps (H17, H18), the 1-cell bar minimum and output-column crowding (V04, V12).
28. S3 residual: a SIGKILLed or dropped upload leaves a unique dot-prefixed tmp file in the hub inbox that nothing cleans up. Readers ignore it.
29. S8 residual: one transcript line with no newline is held whole. There is no line-length cap (design decision: the chunked reader bounds reads, not line length).
30. A limits capture dated more than 5 minutes ahead of the hub clock is ignored (`MAX_CAPTURE_SKEW_S` in `grid_fleet/hub.py`), so a spoke with a badly wrong clock loses its limits display.
31. DONE: a host without read access to the then-private repo got an archive copy instead of a clone. The repo is public now, so that host can use a plain clone; the per-host conversion is tracked outside this repo.
32. Tap latency under saturated load is about 41-43 ms p95 added (`docs/spikes.md` 7.1b). Under the 50 ms bound. The `json` import is the remaining cost.
33. The view clips the agent type column to at most 20 cells with an ellipsis (`BOARD_TYPE_MAX` in `grid_fleet/view.py`), so distinct long type names that share their first 19 characters look identical on screen even though the hub counts them separately. A view decision: widen the column, or disambiguate.
34. Two cosmetic code nits found in the final docs pass (docs left as is; route to the dev role):
    - The plan's `config:` block prints a note that begins `settings.json is not in a layout grid-fleet can reproduce` when the CONFIG file is rewritten in the fallback layout (`_REWRITE_NOTE` in `grid_fleet/install.py` is shared with the settings.json edit).
    - FIXED: `bin/grid-fleet --help` showed an internal description instead of a user-facing one.
35. Idea, not a decision: the view could show a per-host reason when `sessions` is null (today it shows only `unknown`), for example `claude agents unavailable` from the snapshot warning. Motivated by the 8.5 PATH incident (follow-up 8).

36. `GRID_FLEET_CLAUDE_BIN` is honoured by the install-time `claude` warning but is NOT recorded in the timer unit (only `PATH` is). A user who relies on that variable gets no warning, yet their ticks will not see it. Fix options: record it in the unit, or add a `claude_bin` config key. Found by the installer polish agent.

37. Idea, not decided: surface "push failing" to the person watching. Today a host that fails every push just ages to grey `unknown` on the hub, with the reason only in its local timer log. Options: record the last push result in the snapshot (the hub only sees snapshots that arrived, so a failing host cannot report its own failure; this would show the previous failure on the next success), or a hub-side hint when a host is stale for longer than expected. Motivated by the tunnel incident (`docs/spikes.md`).
38. Describe only (QA of the push retry is checking this): with retries, the push part of one tick can take up to 200 s (3 x 60 s backstop + 5 s + 15 s). That is under the shortest interval `install` accepts (300 s). `push.py` has no lock or overlap guard of its own; whether launchd and systemd already refuse to start a tick while the previous one runs was not checked here. Act on QA's finding, not on this note. See follow-up 43.
39. The idle column is dropped at <63 cols; no other column-dropping rule exists.
40. Ctrl-C during a push retry wait prints a traceback (found by QA of the push retry).
41. A permanent ssh error (for example a bad alias) is now retried, so it costs about 20 s per tick (the 5 s and 15 s waits).
42. Push-retry test gaps from QA: m17 and m35 are uncovered, and the worst-case-duration test is tautological.
43. Unverified: the systemd overlap behaviour, that is, what happens when a tick is still running when the next one fires (extends follow-up 38).

## Follow-up change: `warn-missing-statusline-tap` review findings (44-56; 49 and 50 fixed, the rest open)

The open ones are to be handled in a follow-up change (not yet created). Found in review of `warn-missing-statusline-tap`; each checked by reading `grid_fleet/tapwatch.py` and `grid_fleet/install.py`. 50-54 are pre-existing behaviour in `grid_fleet/install.py`; 53 and 54 were found while fixing 50, by running the recogniser; 55 and 56 were raised by the gates on that fix.

44. Low: the splitter (`_tokens` in `grid_fleet/tapwatch.py`) can read a `#` as a comment where the shell would not, and so hide a running tap: inside backquotes (it drops the rest of the line, past the closing backquote), directly after a `)` that closes a substitution, or after a carriage return. `collect` then warns "missing" falsely. Where the command starts like the wrapper, `install --statusline` and uninstall still count the tap (`design.md` R14), but the uninstall text's "the next collect resumes watching" is false there. With the call further along (for example after `` x; `#`; ``), `install --statusline` offers to wrap a second time (behind its diff and `y`).
45. Low: commands the splitter cannot judge (a heredoc containing an apostrophe, `$'..'` quoting, over 64 KiB, deeper quoting than `MAX_DEPTH`) are treated by `install --statusline` as having no tap, unless the command is the wrapper itself, or its second to fourth words are the wrapper's, the whole text splits on white space with balanced quotes and no comment hides the call. Still unseen, for example: `<wrapper> | cat <<EOF` with an apostrophe in the body; over 64 KiB, `echo ok && <wrapper>` or a later comment holding an apostrophe. `collect` reports an over-length command as "check failed" and the others as "missing". Where such a command is counted as inline, the uninstall text "the next collect resumes watching" is false: over 64 KiB the probe returns FAILED, otherwise MISSING, and either way the file is not re-adopted. See also 55 and 56.
46. Low: textual mentions count as installed, for example after `echo` or after `||`, so a tap lost that way is not reported and `install --statusline` says already wrapped. The textual check is accepted in the change's `design.md` (R12).
47. Low, needs a maintainer decision and a spec delta: an unusable record file silently drops the watched paths. `read_record` returns none, `collect` adds no warning for the record itself, and the next write replaces the file. `design.md` R1 currently specifies "counts as empty".
48. Low: the number of record entries is not capped (only the 64 KiB file size on read), and `collect` probes every one. `_write_record` has no size check either, so it can write a record over 64 KiB that then reads as unusable (see 47).
49. FIXED (with 50): for `#/path ... tap --` with no space after `#`, `install --statusline` said already wrapped while `collect` warned "missing". The strict recogniser now rejects comments, and a leading comment is judged at any length (`tapwatch.comment_hides_tap`), so install offers to wrap it.
50. FIXED (change `warn-missing-statusline-tap`, `design.md` R14; QA and security PASS at `853fb55`): the strict recogniser also accepted glued forms such as `x;<wrapper>`, `<wrapper>>log` and the commented-out wrapper, and uninstall rewrote the whole command. Only a command that is the wrapper and nothing else is restored now (`tapwatch.is_one_command`); other forms are not rewritten, and take the inline-tap path where a tap is seen.
51. Low, pre-existing: the uninstall refusal for a wrapper with an unrecognised tail prints the whole `statusLine` command to the terminal (`_original_from_tap` in `grid_fleet/install.py`, around line 610). The same refusal also prints the config's saved `statusline_original`, when there is one (`plan_statusline_restore`). Both can hold secrets.
52. Low, pre-existing: `_show` in `grid_fleet/install.py` passes raw DEL and C1 characters through to the terminal (`json.dumps` with `ensure_ascii=False` escapes neither).
53. Low, pre-existing, needs a maintainer decision: the strict recogniser does not check the first word. A hand-written single command such as `nice <grid-fleet> tap --`, `LANG=C <grid-fleet> tap --` or `echo <grid-fleet> tap --` counts as the wrapper, and uninstall replaces it, dropping that word (behind its diff and `y`). grid-fleet itself always writes an absolute interpreter path there.
54. Low, pre-existing: a wrapper whose original was re-quoted by hand is read with `shlex`, not as a shell reads it. For example `/bin/sh -c "echo \$HOME"` restores `echo \$HOME`, backslash included. The forms grid-fleet writes are not affected. Also: a trailing carriage return is stripped with the surrounding white space on restore, although to a shell it is part of the last argument, so `<wrapper>` followed by a CR restores the original without it. A CR elsewhere in the command also separates words for the recogniser, unlike in a shell.
55. Security finding on the fix: `tapwatch.comment_hides_tap` judges only the first call. `#<wrapper>`, a newline, then a live wrapper that the presence check cannot see (text it cannot cut, or over 64 KiB) is reported as hidden, so `install --statusline` offers a wrap (behind its diff and `y`) and the tap then runs twice. Over 64 KiB this is new in `e6b0aa6` (before it, such a command counted as wrapped); with uncuttable text under 64 KiB the wrap was already offered at `a6c1948`. Suggested fix: do not report the call as hidden if the tap call also matches on a later line.
56. Raised by both gates, cheap: the inline uninstall text (`UNINSTALL_INLINE_TAP`) says the next `collect` resumes watching, which is false for a command `collect` cannot see the tap in (see 44, 45). The text, with "still running", also fires on some broken or commented-out commands where the tap does not run, for example `(<wrapper>`. Suggested fix: a second fixed string, with no command text, for the commands `collect` cannot see, and the matching change to the `install-timers` delta.

## Follow-ups from QA of `keep-highest-limit-figure` (57-59; all Low or informational; 57 fixed)

57. FIXED (`_clean_window` treats a `used_pct` outside 0-1000 as unusable, in the payload and the stored file). Was Low: a stored `used_pct` above 1000 is never replaced by a lower one for the same `resets_at`, and the hub treats it as unusable, so that window shows `unknown` until reset or until `limits.json` is deleted. Values 101-1000 show as `100%` until reset.
58. Pre-existing: a deeply nested `limits.json` is never recovered from; the tap leaves it in place and `collect` exits with `RecursionError`. Needs write access to the state dir.
59. Informational (follows R3): a snapshot with a bogus far-future `resets_at` is shown again once every other capture has expired. Delete that host's inbox file.

## Remote

- `origin` is `oneafrikan/grid-fleet`, PUBLIC (flipped 2026-11-05 after the 9.3 grep passed and the security gate was GO). `main` is pushed.
- Do not change visibility or the remote without the maintainer.

## Future decisions: outcomes roster (v2 idea, undecided)

An "outcomes roster": not a task list, a team-roster-style view of what is being built and where (outcome, repo@branch/worktree, machine, active sessions, state). Leaning: a v2 view over the same snapshots, with opt-in repo/branch fields (changes the privacy contract). Not in the archived `fleet-tracer-bullet`.

Questions to answer before specifying it:

1. Is an "outcome" an OpenSpec change, a branch, or a free-text goal you type?
2. Should it be auto-derived, hand-declared, or the hybrid?
3. Should it be a tab in grid-fleet's TUI, or its own tool?
4. Should it wait until grid-fleet's tracer bullet is done?
