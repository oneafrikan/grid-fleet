# Spike results

Append-only. Numbers only: no paths, names, ids or transcript content. Each unit adds its
own section.

## U2 / Group 2 spikes

Run on the reference machine (macOS, Apple Silicon, stock `/usr/bin/python3` 3.9.6, run with
`-I`). Scripts were throwaway and are not in the repo.

### 2.1 Naive full scan of the projects dir (files modified in the last 8 days)

| Measure | Value |
|---|---|
| `*.jsonl` files, all ages | 488 |
| `*.jsonl` files modified in last 8 days (main + subagent) | 98 |
| Total size of those files | 130.5 MB |
| Largest single file | 10.1 MB |
| Directory walk + stat to list them | 0.08 s |
| Naive scan, first pass (read + `json.loads` every line) | 0.50 s |
| Naive scan, second pass (OS cache warm) | 0.34 s |
| Lines parsed | 33,761 (0 unparseable) |
| Hot-cache incremental floor (walk + stat all files, read nothing), 3 passes | 0.004 s each |

Caveats:

- Cold cache cannot be forced without sudo, so "first pass" is the first pass in a fresh
  process, not a guaranteed cold-disk read. The files had very likely been read recently.
  Treat 0.50 s as a best case for a cold read, not a measured cold read.
- Python's C `json` makes the naive scan cheap on this corpus. The offset cache is NOT
  justified by this corpus alone: a naive rescan is already under 1 s. It is justified by
  (a) the spec scenario that a warm run reads only appended bytes, (b) cost scaling with
  corpus size (linear in bytes for the naive scan, near-constant for the cache; a heavy
  user, slow disk or a genuinely cold cache will be many times slower), and (c) retention of
  usage after the 30-day log cleanup, which a rescan cannot give.

Verdict:

- PASS. Figures exist. The hot-cache incremental design is ~4 ms of stat work plus the bytes
  appended since the last run, far under the 5 s fail line.
- The 2 s warm budget in the spec is CONFIRMED (no revision proposed). Measured headroom is
  large (naive 0.34 to 0.50 s; incremental floor 0.004 s).
- `CLAUDE_CONFIG_DIR` relocation check: was pending at this point; done later, result YES (see "2.1 sub-check" below).

### 2.3 Duplicate usage lines: three counting rules on the three largest main sessions

Output-token sums. Rule (a) every line carrying `message.usage`; rule (b) consecutive lines
with the same `message.id` collapse, keep the last; rule (c) last per `message.id` globally.

| Session | Size | Usage lines | Lines with no id | Distinct ids | (a) every line | (b) consecutive collapse | (c) last per id | b = c |
|---|---|---|---|---|---|---|---|---|
| 1 | 10.2 MB | 590 | 0 | 293 | 823,286 | 210,908 | 210,908 | yes |
| 2 | 10.1 MB | 555 | 0 | 255 | 671,046 | 257,689 | 257,689 | yes |
| 3 | 7.3 MB | 497 | 0 | 211 | 834,277 | 286,422 | 286,422 | yes |

Verdict:

- PASS. Rule (b) equals rule (c) on all three. Keep rule (b), as `design.md` decided.
- Rule (a) overcounts by roughly 2.6x to 3.9x, so the collapse is required, not optional.
- Every usage line in the sample carried a `message.id`. Lines without an id are never
  collapsed by the implementation (nothing to match on).

### 2.8 Cold and warm `collect` on the real corpus (reference machine)

Run on the maintainer's macOS laptop, real Claude directory, at commit `47f418f`. Numbers only.

| Run | Wall time |
|---|---|
| cold (empty offsets cache; OS file cache probably warm) | 1.20 s |
| warm, run 1 | 0.16 s |
| warm, run 2 | 0.16 s |

Verdict:

- PASS. Warm 0.16 s against the 2 s budget.
- "Cold" here means the offsets cache was empty, not that the OS file cache was cold (it cannot be
  forced without sudo, same caveat as 2.1).

### 2.1 sub-check: does `CLAUDE_CONFIG_DIR` relocate the projects dir?

- Method: a throwaway `claude -p` with `CLAUDE_CONFIG_DIR` set to an empty temp dir.
- Result: YES. A transcript `projects/<dir>/<uuid>.jsonl` was written under the temp config dir.
- The session reported "Not logged in", so no API call was made and no credentials were copied.
  The temp dirs were removed afterwards.
- Claude Code version observed on that laptop: 2.1.318. The code's tested list holds 2.1.305;
  task 9.4 records the final version.
  - Update 2026-11-05: the tested list now also holds 2.1.304, 2.1.311 and 2.1.318 (verified on real hosts).

## Fleet bring-up (real hosts)

Run by Claude Code at the human's request on 2026-10-21, at commit `7a17dc6`. Numbers and facts
only; no transcript content.

Topology:

- 1 hub (Ubuntu 24.04, always on, hub config `local`) and 3 spokes: a macOS arm64 laptop
  (stock Python 3.9.6), an Ubuntu 24.04 workstation, and a second macOS arm64 laptop.
- Spokes push over ssh through a Cloudflare-tunnel mesh (`ProxyCommand cloudflared access ssh`,
  `BatchMode`, `ConnectTimeout=10`).
- Each spoke cloned the repo at `7a17dc6` from the private remote, ran the test suite, wrote a
  config outside the repo, ran `collect` twice and `push` once to the hub.
- All three pushes exited 0. The hub inbox listed all four `<host>.json` files at mode 0600:
  1001 to 1149 bytes (spokes), 1045 bytes (hub).

Test suite at `7a17dc6`: 253 tests OK, 1 skip, on every platform below. The skip was not
investigated on 3.12.

| Platform | Python | Wall time |
|---|---|---|
| macOS arm64 laptop (clone test) | 3.9.6 (stock) | about 27.6 s |
| macOS arm64 (build machine, earlier) | 3.9.6 (stock) | about 28 s |
| Ubuntu 24.04 hub | 3.12.3 | 6.5 s |
| Ubuntu 24.04 workstation | 3.12.3 | 6.8 s |

Timings (Ubuntu hub, small corpus: 24h output 35,664 tokens, 7d output 104,351):

| Step | Time |
|---|---|
| `collect`, first run | 0.081 s |
| `collect`, second (warm) run | 0.033 s |
| local `push` (hub to itself) | 0.035 s |
| spoke `push` to hub over the mesh (work laptop) | 0.56 s wall |

Earlier throwaway test pushes to two Ubuntu machines took 1.5 s and 2.0 s wall (one 1122-byte file
each). One was byte-identical to the local snapshot; the other was structure-validated. The test
files were removed afterwards.

Throwaway real-ssh transport test (earlier the same day):

- `BatchMode` ssh through the mesh works non-interactively.
- The hub-side upload script, including the newline check, ran under both real non-interactive
  shells.
- Cleanup was verified.

`view` on the hub, rendered in a detached tmux session and captured as text:

- Fits and reads correctly at 120x40 and 80x24 with 6 hosts listed: 4 fresh, and 2 expected hosts
  that never reported, rendered as `unknown (never reported)`.
- Footer showed `4 of 6 hosts fresh`.
- Totals matched a hand sum: 24h output about 1.7M, 7d output about 4.0M, 2 busy.
- `q` exits cleanly.
- NOT judged: colours and real-terminal resize (text capture only).

Findings:

1. On the two Ubuntu hosts `claude` is installed in `~/.local/bin`, which is not on the
   non-interactive ssh PATH. With the default PATH, `claude agents --json` is unavailable, so
   `sessions` is null with warning `claude agents unavailable`. With `~/.local/bin` on PATH it
   works. Timers (launchd, systemd) will hit the same thing. The Group 8 installer MUST record the
   install-time PATH (`design.md` already says so). Config has no `claude` path key; only
   `GRID_FLEET_CLAUDE_BIN` or PATH can fix it.
2. The remaining warning on every host is `claude 2.1.306 not in tested versions` (the tested list
   holds 2.1.305). Expected behaviour. Adding the version to the tested list is task 9.4 and needs
   the human.
   - Update 2026-11-05: 2.1.304, 2.1.311 and 2.1.318 were verified on real hosts and added; the tested list
     is now 2.1.304, 2.1.305, 2.1.311 and 2.1.318, so 2.1.306 would still warn.
3. No timers exist yet (Group 8), so all pushes were manual.

### Fleet bring-up, second round (two more machines)

Two more machines were onboarded as spokes later, so six hosts now report to the hub.

| Platform | Python | Suite result |
|---|---|---|
| Arch-based Linux | 3.14 | 253 tests OK, 1 skip (at the commit that machine was on) |
| Ubuntu-based Linux server | 3.12 | 253 tests OK, 1 skip (at the commit that machine was on) |

- Each ran `collect` and `push`; both deliveries reached the hub. All six hosts now have an inbox file.
- The server could not read the private repo with its own GitHub identity, so it received a
  `git archive` copy without `.git`. The repo is public now, so that host can use a plain clone.

Stale-versus-fresh observation:

- A host paused beyond 2 x its interval showed grey `unknown` and was left out of the totals
  (the observation behind the 5.1 sign-off).
- Consequence for limits: at 47f418f the hub built the limits strip from fresh hosts only. The
  maintainer decided to include stale hosts' limits; that change is merged (the strip now shows the
  newest capture per window per account, with its age). Totals, leaderboard and sparkline still
  exclude stale hosts.

## U7 / Group 7 spikes

Run on the reference machine (macOS, Apple Silicon) on 2026-11-04, at commit `77d8e53`. Prototype
tap and all scripts were throwaway and are not in the repo. The statusLine was a synthetic Python
script that exits 0 with no output unless two gating env vars are set, otherwise prints one line
and exits 3 (non-zero on purpose, to exercise exit-code passthrough). No real statusLine or
settings were read.

### 7.1 Tap overhead and chaining (50 timed invocations per cell, 5 warm-up, direct and tapped runs interleaved)

Stock `/usr/bin/python3` 3.9.6 (target), two full runs:

| Gating vars | Run | Direct p50 / p95 (ms) | Tapped p50 / p95 (ms) | Added p50 (ms) | Added p95 (ms, p95 of tapped minus p95 of direct) | stdout and exit code byte-identical |
|---|---|---|---|---|---|---|
| unset (script exits early, rc 0) | 1 | 19.1 / 24.5 | 45.4 / 50.8 | 25.3 | 26.3 | yes |
| unset | 2 | 18.1 / 19.1 | 43.0 / 45.5 | 24.9 | 26.3 | yes |
| set (prints line, rc 3) | 1 | 19.5 / 21.8 | 45.7 / 51.3 | 26.2 | 29.4 | yes |
| set | 2 | 19.3 / 22.8 | 46.0 / 51.9 | 26.0 | 29.1 | yes |

Homebrew `python3` on PATH (3.14.6), one run, tap and original both under it:

| Gating vars | Direct p50 / p95 (ms) | Tapped p50 / p95 (ms) | Added p50 (ms) | Added p95 (ms) | Identical |
|---|---|---|---|---|---|
| unset | 16.7 / 17.5 | 42.2 / 45.3 | 25.4 | 27.8 | yes |
| set | 17.1 / 22.1 | 43.2 / 51.2 | 25.7 | 29.1 | yes |

Notes:

- Worst added p95 across all cells: 29.4 ms, under the 50 ms bound. Margin is about 20 ms.
- The added cost is one extra interpreter start plus one subprocess spawn. It does not scale with
  the original's own cost.
- Here the original was itself a Python script. A shell original would not change the tap's
  own added cost (the tap is the same code path), but absolute tapped totals would be lower.
- Full environment passed through unchanged (the gating vars reached the original in the set case).
- 3.9 and 3.14 differ by under 3 ms added p95. Timings varied run to run by up to about 6 ms at p95.

Verdict:

- PASS. p95 added latency under 50 ms in both env cases and output identical in both. The 50 ms
  bound in the spec is CONFIRMED. Shell-wrapper fallback not triggered.

### 7.1b Tap overhead of the real tap, before and after the fast path (QA finding F1)

Same method as 7.1 (50 timed invocations per cell, 5 warm-up, direct and tapped interleaved,
synthetic gated original, gating env var unset or set), but timing the real `bin/grid-fleet tap`.
Before = commit `a3564c0` (tap reached through `cli` and `config`). After = commit `48b2b9c` (tap
dispatched before `cli`, no argparse/dataclasses/typing/tempfile/subprocess import).
"Load" = one busy-loop process per core running during the cell. Added p50 = tapped p50 minus
direct p50; added p95 = tapped p95 minus direct p95. All values in ms. Other work was running on
the machine, so absolute values vary a few ms run to run.

`/usr/bin/python3` 3.9.6 (target), two interleaved full runs:

| Load | Gating vars | Run | Before added p50 / p95 | After added p50 / p95 |
|---|---|---|---|---|
| idle | unset | 1 | 40.7 / 42.2 | 23.7 / 27.3 |
| idle | unset | 2 | 40.7 / 42.8 | 22.1 / 30.7 |
| idle | set | 1 | 42.5 / 54.7 | 22.6 / 23.8 |
| idle | set | 2 | 40.2 / 42.7 | 21.9 / 22.9 |
| load | unset | 1 | 58.5 / 65.7 | 40.5 / 40.8 |
| load | unset | 2 | 60.4 / 63.3 | 39.4 / 43.0 |
| load | set | 1 | 60.8 / 64.4 | 40.4 / 42.0 |
| load | set | 2 | 59.7 / 66.5 | 39.1 / 43.3 |

Homebrew `python3` 3.14.6, one run:

| Load | Gating vars | Before added p50 / p95 | After added p50 / p95 |
|---|---|---|---|
| idle | unset | 43.3 / 51.2 | 20.6 / 24.5 |
| idle | set | 42.0 / 51.8 | 19.1 / 20.4 |
| load | unset | 60.1 / 68.7 | 31.7 / 33.0 |
| load | set | 56.9 / 64.1 | 32.7 / 34.3 |

Interpreter start-up alone, `python -c <import>`, `/usr/bin/python3`, 60 rounds, median in ms:

| Imports | p50 | p95 |
|---|---|---|
| none | 17.2 | 20.5 |
| `json` | 21.9 | 25.5 |
| `subprocess` | 23.2 | 30.0 |
| `json`, `subprocess` | 25.4 | 31.2 |

### 7.2 Missing limits, synthetic payloads (prototype tap, `/usr/bin/python3` 3.9.6)

| Case | Prior file | Resulting file state | Maps to spec |
|---|---|---|---|
| No `rate_limits` | none | no file created (state dir stays empty) | yes (Fresh session) |
| No `rate_limits` | both windows | byte-identical to before (hash match) | yes (file unchanged) |
| `rate_limits` is `{}` | none | no file created | spec silent, same outcome as above |
| Only `five_hour` | none | `captured_at` + `five_hour`; no `seven_day` | yes |
| Only `seven_day` | none | `captured_at` + `seven_day`; no `five_hour` | yes |
| Both | none | `captured_at` + both windows; mode 0600 | yes (Both windows present) |
| Only `five_hour` | `seven_day` resets_at in future | `seven_day` kept with previous values | yes (partial merge) |
| Only `five_hour` | `seven_day` resets_at in past | `seven_day` omitted | yes (partial merge) |
| Only `seven_day` | `five_hour` resets_at in future | `five_hour` kept with previous values | yes (partial merge) |

Other spec scenarios exercised on the prototype:

- Extra payload fields (cwd, session id, transcript path, model, an unknown field inside a window)
  were not present in the written file: yes.
- File mode 0600: yes in every written case.
- No original command: stdout empty, exit 0, slice still written.
- Limits write fails (state path unusable): original stdout and exit code (3) still returned.
- 30 simultaneous taps: final file valid JSON, no leftover temp files.

Observation (not a contradiction, flag for 7.3):

- On a partial merge the single file-level `captured_at` is set to now, so a carried-forward window
  looks as fresh as the one just captured. The spec has one `captured_at`, so per-window age
  cannot be recovered. The view's `as of <age>` for that window would then understate its age.

Result:

- Synthetic cases: all map to the spec. No spec delta needed from these.
- Real fresh-session observation: done 2026-11-05, see "7.2 real observation" below.

## Real-machine results, 2026-11-05 (tasks 7.2, 8.5)

Observed by the maintainer and the orchestrator on real machines. Numbers and facts only; no
hostnames, paths or payload content beyond the limits fields below.

### 7.2 real observation (first real statusLine payload through the tap)

- Fields present: `rate_limits.seven_day` only, with `used_percentage` 13 and `resets_at` about
  5.6 days ahead of capture.
- Fields absent: `rate_limits.five_hour`. The first payload carried no 5-hour window.
- Units confirmed: `used_percentage` is 0-100; `resets_at` is epoch seconds.
- File result: `limits.json` was written with `seven_day` only (the partial path). A previously stored
  synthetic `five_hour` whose `resets_at` was in the past was dropped, not carried forward.
- View result: the 7d bar showed 13%; the 5h bar showed `unknown  no data`.
- Verdict: PASS. Matches the spec and the synthetic table above: each window can be independently
  absent. No spec delta.

### 8.5 single-machine install (macOS laptop)

- `install --hub <hub-alias> --interval 600`: plan reviewed, then `--apply` and `y`.
- launchd job loaded: `run interval = 600 seconds`, `last exit code = 0`.
- First tick delivered a snapshot to the hub. The tick log shows `collect:` then `push: delivered (ssh)`.
- Interpreter recorded in the job: `/Library/Developer/CommandLineTools/usr/bin/python3` (stock
  macOS Python 3.9, what `/usr/bin/python3` resolves to). Running the installer with Homebrew Python
  would have recorded a Homebrew path that can vanish on a version bump. Run `install` with
  `/usr/bin/python3` on macOS.
- `install --statusline`, run in a real terminal:
  - The exact before/after of `statusLine.command` was shown. The original was a long third-party
    agent-hook script (Orca, credited in the README).
  - The file layout was reproduced, so no rewrite note appeared. All other settings were unchanged.
  - The maintainer typed `y`. A timestamped backup capped at mode 0600 was written next to
    `settings.json`.
  - The tap now runs on every statusLine refresh. `limits.json` was seen updating at the statusLine
    refresh rate. No errors, and the maintainer saw no visible change.

### 8.5 fleet rollout (six machines)

- Timers installed on all six: four Linux systemd user timers, two macOS launchd jobs.
- Every host was fresh on the hub within about 10 minutes of its first tick. Ages at the check:
  52 to 220 s.
- View on the hub: `6 of 6 hosts fresh`, per-host rows, totals equal to the sum of the rows, the 7d
  limit bar, the sparkline and the subagent leaderboard.
- Linger enabled on the three always-on Linux servers and on the Linux laptop, so the timer runs while
  logged out. The installer prints the note and never runs it.

### Incident: `claude` not on the recorded PATH (sessions null)

- What happened: on one macOS host the timer was installed through a non-interactive ssh command.
  Its `PATH` did not include the directory holding `claude` (`~/.local/bin`). The installer records
  the `PATH` at install time, so every tick ran with that `PATH`.
- Symptom: each tick reported `sessions: null` (the view shows only `unknown`) because
  `claude agents --json` could not be run. Same cause as bring-up finding 1 above, now seen through
  a timer.
- Fix applied: reinstalled the timer with that directory on `PATH` for the install command.
- Follow-up: an install-time warning in plan/apply when `claude` is not on the recorded `PATH` is in
  progress in the code (not landed at `a38edcc`). TODO follow-up 8 (PATH recording) bit once.
  Separate idea, undecided: show a per-host reason for null `sessions` in the view.

### Incident: flaky ssh to the hub's tunnel (retry and tunnel fix)

- Symptom: during the rollout about 1 in 4 ssh connections from spokes to the hub failed with
  exit 255, after 20+ seconds. Hosts went grey in bursts.
- Cause: the hub's `cloudflared` log showed repeated `failed to dial to edge with quic: timeout: no
  recent network activity`. The hub's network was dropping its QUIC (UDP) connections to the edge.
  Infrastructure, not a grid-fleet bug.
- Fix, applied by the maintainer on the hub: `protocol: http2` in the tunnel's config (TCP instead of
  QUIC), then a service restart.
- After: 12 of 12 test connections succeeded in 0-1 s (one took 6 s), zero error lines in the tunnel
  log, and all six hosts fresh (`6 of 6 hosts fresh`).
- Code change prompted by it: `push` retries transient ssh transport failures within one tick (up to
  3 attempts, 5 s then 15 s apart; worst case 200 s). Independent QA of the retry: in progress.
- Lesson: the hub's tunnel health decides the fleet's freshness. If hosts go grey in bursts, check
  the tunnel log first.

### Still open (HUMAN)

- 8.1 timers across sleep and reboot (macOS laptop sleep 3+ minutes with a 60 s throwaway agent; Linux
  reboot with and without linger). PARKED (maintainer, 2026-11-05): to be run on the next laptop trip,
  result reported back.
- 4.5: DONE (2026-11-05). The maintainer reviewed the hub view in a real terminal at 6 hosts (limits
  strip, sparkline, leaderboard); layout, colours and resize behaviour are fine as is.
- 2.2 a real `waiting` row: DROPPED (maintainer, 2026-11-05), current evidence is enough. Not verified.
- Claude Code version observed on the laptop: 2.1.318. Recorded in the tested list with 2.1.304, 2.1.305
  and 2.1.311 (9.4, done); the change is archived.

## Verification of Claude Code 2.1.336 (2026-12-04)

One Linux host, real Claude directory, read-only. Throwaway scripts, not in the repo. Field names,
types and counts only.

`claude agents --json` (CLI 2.1.336):

- Exit 0, 0.10 s, a JSON list of 6 rows.
- Every row: `kind` (str), `status` (str), `pid` (int), plus `cwd`, `name`, `sessionId` (str) and
  `startedAt` (int). All 6 were `interactive` with a live pid: 4 `idle`, 2 `busy`.
- Not seen: a `waiting` row (still unverified, see 2.2) or a `background` row.

Transcripts with lines whose `version` is 2.1.336 (6 files: 2 main, 4 subagent; 101 assistant usage
lines at the time of the check):

- Paths are `<project>/<session>.jsonl` and `<project>/<session>/subagents/agent-<id>.jsonl`. No
  other `.jsonl` shape among all 56 files modified in the last 8 days (any version).
- Only `assistant` lines carried `message.usage`. All had a string `message.id` and a
  `...T..:..:...sssZ` timestamp. The four token counts the collector reads were all ints.
- The set of `usage` key names equals that of every other version with usage lines on this host,
  including the already tested 2.1.318.
- All 4 subagent transcripts had an `agent-<id>.meta.json` with a string `agentType`.
- 0 unparseable lines.
- Duplicate rule (2.3): rule (b) equals rule (c) in all 6 files (output tokens: every line 123,878;
  rule (b) 46,352; rule (c) 46,352). The sample is much smaller than in 2.3: the two main sessions
  were about 1.0 MB and 0.7 MB.

Collector run on the same corpus (throwaway state dir, no push):

- Cold 0.48 s, warm 0.14 s, exit 0, `warnings` empty, sessions and tokens both populated.
- `tokens.last_7d` (all four fields) equals an independent rule (c) recount of the same consumed bytes.

Verdict:

- PASS. 2.1.336 added to the tested list.
- Not repeated: the `CLAUDE_CONFIG_DIR` relocation sub-check (needs a new session). Not checked: macOS.
- statusLine observation (reported by the requester of this check, not re-captured during it): a payload
  on 2.1.336 carried `rate_limits.seven_day` and no `five_hour`. Same as 7.2; the statusLine docs say
  each window may be independently absent.

## 6.2 missing statusLine tap on a real machine (2026-12-04, `warn-missing-statusline-tap`)

Run by Claude (the main session) at the maintainer's explicit request, although the task is marked
HUMAN. One macOS spoke (timer installed, tap wrapping a pre-existing statusLine command) and the hub,
checkouts fast-forwarded to `14892b8`. Recorded from that session's observations. Hub checks used a
freshly started `view` rendered in a throwaway terminal session, not a long-running one.

- Baseline, 1 tick after the upgrade: record lists the settings file, 0 tap warnings, no line on the hub.
- Tap replaced: both files backed up, then a script set `statusLine.command` to `echo tap-test` (no
  editor) and verified no other key changed.
- 1 timer tick later: snapshot carries `statusLine tap missing`, the hub shows the line under that 1
  host only, the setting still reads `echo tap-test`.
- `install --statusline` under a pseudo-terminal: diff showed before `echo tap-test`, after the tap
  wrapping it; a script sent `y` after checking that.
- 1 tick later: 0 tap warnings, no line.
- Restore: only `statusLine.command` / `statusline_original` differed; both files restored byte for
  byte. `install --statusline` reported already wrapped and asked nothing.
- Snapshot taken after the restore: 0 tap warnings, no line on the hub.
- Cleanup: 3 backups deleted (2 from the check, 1 from the installer).

Verdict: PASS. The line was seen and was seen to clear.

## Verification of Claude Code 2.1.319 and 2.1.333 (2026-12-04)

Real Claude directories, read-only. Throwaway scripts piped over ssh, not in the repo. Field names,
types and counts only. Neither version was added to the tested list.

The collector was run differently from the 2.1.336 check: the scan, summary and session functions of
`sources_claude.py` (at `fe21a88`) were executed in memory with the offset cache held in memory, so
nothing was written on the hosts. The `collect` command itself, the snapshot builder and the
statusLine tap check were not run, and no settings file was opened.

### 2.1.319 (two macOS hosts, system Python 3.9.6)

Both CLIs reported 2.1.319.

| Measure | Host 1 | Host 2 |
|---|---|---|
| `claude agents --json` | exit 0, 0.19 s, empty list | exit 0, 0.16 s, empty list |
| `*.jsonl` files, all ages | 52 | 5 |
| `*.jsonl` files modified in last 8 days (any version) | 0 | 0 |
| Age of the newest `.jsonl` | 10.9 days | 28.8 days |
| Transcripts with lines whose `version` is 2.1.319 | 1 main, 0 subagent | 0 |
| Assistant usage lines on 2.1.319 | 1 | 0 |

- The one usage line is a `<synthetic>` placeholder with all four token counts zero. It had a string
  `message.id`, a `...sssZ` timestamp, int token counts, and the same `usage` key names as 2.1.304,
  2.1.310, 2.1.311 and 2.1.318 on that host.
- Collector functions: 0 files matched the 8-day window on both hosts, all totals zero, no scan
  warnings. This exercises nothing of 2.1.319.

Not verified on 2.1.319:

- The `agents --json` row shape (`kind`, `status`, `pid`): there were no rows.
- `message.usage` from a real API response.
- Subagent transcript paths, `agent-<id>.meta.json` and `agentType`: no subagent transcript.
- The duplicate rule (2.3): one line of zeros tests nothing.
- Token totals against an independent recount: no file in the window.

Verdict:

- NOT VERIFIED (too little data). 2.1.319 not added. Nothing seen contradicts the layout.

### 2.1.333 (one Linux host)

`claude agents --json` (CLI 2.1.333):

- Exit 0, 0.22 s, a JSON list of 1 row.
- The row had `kind` (str), `status` (str), `pid` (int), plus `cwd`, `name`, `sessionId` (str) and
  `startedAt` (int). It was `interactive`, `idle`, with a live pid.
- Not seen: a `busy`, `waiting` or `background` row.

Transcripts with lines whose `version` is 2.1.333 (6 files, all main, none also holding another
version; 41 assistant usage lines; main sessions 0.45 to 0.84 MB):

- Paths are `<project>/<session>.jsonl`. Among all 20 files modified in the last 8 days (any version)
  there were 9 main and 11 subagent paths and no other shape.
- Only `assistant` lines carried `message.usage`. All 41 had a string `message.id`, a `...sssZ`
  timestamp and four int token counts. None was a `<synthetic>` placeholder.
- The set of `usage` key names equals that of every other version with usage lines on this host
  (2.1.289 to 2.1.332), including the already tested 2.1.311.
- No line type appears on 2.1.333 that other versions on this host lack.
- 0 unparseable lines.
- Duplicate rule (2.3): rule (b) equals rule (c) in all 6 files (output tokens: every line 26,526;
  rule (b) 12,778; rule (c) 12,778).

Collector functions on the same corpus (all versions in the window):

- Cold 0.22 s, warm under 0.01 s, no scan warnings, 20 files matched, all 6 of the 2.1.333 files
  among them. The only version warning was the expected `not in tested versions`.
- `tokens.last_7d` (all four fields) equals an independent rule (c) recount of the same consumed bytes.

Not verified on 2.1.333:

- Subagent transcript paths, `agent-<id>.meta.json` and `agentType`: no subagent transcript holds a
  2.1.333 line. None of the 6 sessions has a `subagents` directory, and their lines show no sidechain
  or `agentId` marker, so no sign that a subagent ran in them. The 11 subagent paths above belong to
  other versions.

Verdict:

- INCOMPLETE. Everything that could be checked matched, but the subagent half of the layout (the
  leaderboard, and subagent token totals) had no 2.1.333 data. 2.1.333 not added.
- To finish: re-check once a 2.1.333 session on some host has run a subagent.
  - Update 2026-12-04: done, 2.1.333 added. See "Re-check of Claude Code 2.1.333" below.

## Re-check of Claude Code 2.1.333 (2026-12-04)

Same Linux host, same read-only method (collector functions of `sources_claude.py` at `bf66cb9`, run
in memory; `collect` itself not run). The CLI still reported 2.1.333.

To produce the missing data, one short non-interactive task that launches exactly one
general-purpose subagent was run there from an empty temporary directory, with the maintainer's
approval. It exited 0. That run was reported by the requester of this check; the check itself started
no session.

Subagent half of the layout (1 subagent transcript with 2.1.333 lines):

- Path is `<project>/<session>/subagents/agent-<id>.jsonl`. The parent `<project>/<session>.jsonl`
  exists and holds 2.1.333 lines. The `subagents` directory held that file and its meta file only.
- `agent-<id>.meta.json` exists, with a string `agentType` equal to `general-purpose`. Other fields
  were present; the collector reads none of them.
- 20 lines, 0 unparseable: 17 with `version` 2.1.333 and 3 without a `version`. All had a string
  `agentId`; 15 had `isSidechain` true.
- 1 usage line, on an `assistant` line, not a `<synthetic>` placeholder: string `message.id`,
  `...sssZ` timestamp, four int token counts, same `usage` key names as the 2.1.333 main sessions.
  Its `message.id` carries no usage in any other 2.1.333 file.
- A `data-flow-records` line type, which has no `version` field, occurs in files from 2.1.328 on
  this host (2,738 lines in 140 files). None carries `message.usage`.

Whole 2.1.333 corpus (10 files: 9 main, 1 subagent; 57 assistant usage lines):

- Only `assistant` lines carried `message.usage`. All 57 had a string `message.id`, a `...sssZ`
  timestamp and four int token counts. `usage` key names equal those of every other version with
  usage lines on this host, including the already tested 2.1.311. 0 unparseable lines.
- All 26 files modified in the last 8 days (any version) are main (12) or subagent (14) paths.
- Duplicate rule (2.3): rule (b) equals rule (c) in all 10 files (output tokens: every line 35,694;
  rule (b) 16,739; rule (c) 16,739).
- `claude agents --json`: exit 0, 0.23 s, 1 row with the same fields as above, `interactive`, `idle`,
  live pid.

Collector functions:

- Cold 0.25 s, warm under 0.01 s, 26 files matched, no scan warnings, no `unknown` leaderboard rows.
- `tokens.last_7d` (all four fields) equals an independent rule (c) recount of the same consumed bytes.
- The 2.1.333 subagent entry is labelled with the meta file's `agentType`. It adds 1 invocation to
  that leaderboard row, and its tokens to `tokens.last_7d`, matching its own rule (c) recount.

Limits:

- The subagent sample is 1 transcript with 1 usage line, from a non-interactive run, so the duplicate
  rule was not exercised on a 2.1.333 subagent message split over several lines.
- Not seen: a `busy`, `waiting` or `background` row.
- Not checked: macOS, the `CLAUDE_CONFIG_DIR` relocation sub-check, statusLine `rate_limits`.

Verdict:

- PASS. 2.1.333 added to the tested list.
- 2.1.319 unchanged (not added): a similar run on one of its hosts failed to authenticate (reported
  by the requester of this check), so it produced no usable data.

## Highest limit figure and taller token chart, real-machine checks (2026-12-04)

- Reset times (1.3, run by Claude at the maintainer's request): `seven_day.resets_at` identical on 2
  hosts of 1 account. `five_hour` unverified: neither host held one.
- Stale figure (5.2, run by Claude at the maintainer's request, throwaway home and state directory):
  tap fed 13% then 6% for 1 reset time keeps 13%. With a second synthetic host holding a newer 6%,
  `view` shows 13% aged 10 min, the high figure's own age. Nothing reached the real inbox.
- Strip against `/usage` (5.3, maintainer): both 15%.
- Token chart in a real terminal (1.4, maintainer): looks right.

