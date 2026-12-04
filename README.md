# grid-fleet

A btop-style terminal dashboard for your Claude Code sessions across all your machines.

**Status: pre-alpha, public. Groups 1-8 are built and independently QA'd: the tracer bullet (collect, push, view), the subagent leaderboard and sparkline, the limits strip, and the timer and statusLine installers. The security review gate is GO and the public-readiness check (9.3) passed. Verified on real machines: `install --apply` and `install --statusline` (task 8.5), a fleet of six hosts reporting to one hub, a real limits capture (7.2), and the hub view in a real terminal (4.5). Not yet verified: the timers across sleep and reboot (8.1, parked until the maintainer next travels with a laptop). The [missing statusLine tap warning](#missing-statusline-tap-warning) has passed its security review and a check on a real machine. The [highest-figure rule for limits](#which-limits-figure-is-shown) has passed independent QA and is not yet checked on a real machine (tasks 5.2, 5.3).**
The specs are in [`openspec/specs/`](openspec/specs/); the original plan is archived in [`openspec/changes/archive/2026-11-05-fleet-tracer-bullet/`](openspec/changes/archive/2026-11-05-fleet-tracer-bullet/).

## What it is

Running Claude Code on several machines gives no single view of the fleet. grid-fleet shows, in one terminal:

- Sessions running on each machine, split busy / waiting / idle (idle is an open session sitting at the prompt).
- Token usage: output tokens as the headline, input and cache tokens as a muted second line.
- Which subagent types do the work over the last 7 days (the main session counts as an agent).
- Your Max-plan 5-hour and 7-day limits, shown once per account, with the age of the figure.

A host that has not reported recently shows as grey `unknown`, never as zero. It shows "now" only: no history is stored in v1.

Synthetic example (80x24, invented host names and numbers):

```
┌ grid-fleet ──────────────────────────────────────────────── 2026-10-21 11:06 ┐
│ LIMITS  account default                                                      │
│ 5h  ████████▍░░░░░░░░░░░ 42%      resets 13:13 (in 2h07m)  as of 5m ago      │
│ 7d  ███▋░░░░░░░░░░░░░░░░ 18%      resets Mon 06:06 (in 4d19h)  as of 5m ago  │
├ HOSTS ───────────────────────────────────────────────────────────────────────┤
│ host     busy    wait    idle  out 24h   out 7d  age                         │
│ alpha       2       1       1     412k     3.1M  3m                          │
│   in+cache 24h 56.3M · 7d 429.6M                                             │
│ beta  unknown                                    stale 41m                   │
│ gamma unknown (never reported)                                               │
│ total       2       1       1     412k     3.1M                              │
├ OUTPUT TOKENS / DAY (7d) ────┬─ SUBAGENTS (7d, invocations) ─────────────────┤
│ max 700k                     │  1 main             ███████████     38   900k │
│       ▃  █  ▅                │  2 core-researcher  ███             12   210k │
│ █  █  █  █  █                │  3 grid-backend-dev ██               7   150k │
│ █  █  █  █  █  █  ▄          │  4 grid-qa-engineer █                4    90k │
│ 15 16 17 18 19 20 21         │  5 Explore          █                3    40k │
├──────────────────────────────┴───────────────────────────────────────────────┤
│ q quit   r refresh                                        1 of 3 hosts fresh │
└──────────────────────────────────────────────────────────────────────────────┘
```

- The token chart fills the height of the subagent list beside it: one column per day, labelled with the day of the month. `max <value>` is the largest day; it follows the title when the column is wide enough. With only two rows to spare it is a single row of bars with the first and last date, and below 72 columns it is left out.
- The hosts table spaces its columns by terminal width: the compact layout above below 100 columns, wider gaps and cells from 100, and wider again from 140.
- `beta` is stale (its file is older than 2 x its interval) and is left out of the totals, the leaderboard and the sparkline. Its limits are still used: any host's capture can supply a limits bar, whether the host is fresh or stale (see [Which limits figure is shown](#which-limits-figure-is-shown)).
- `gamma` is listed in `view.expected_hosts` but has never reported.
- A fresh host whose statusLine tap has disappeared gets an extra line, `statusLine tap missing`, under its row (see [Missing statusLine tap warning](#missing-statusline-tap-warning)). It is the only snapshot warning the view shows. When the hosts do not all fit, such a host drops its `in+cache` line to make room.

## Install

Requirements:

- Python 3.9 or newer, standard library only. Stock macOS Python 3.9 works.
- macOS or Linux. Windows is not supported.
- Claude Code (the only supported agent in v1).
- `ssh` on each spoke, and `sshd` plus a POSIX shell on the hub. Nothing else is installed on the hub.

Clone and symlink (on every spoke, and on the hub for `view`):

```
git clone https://github.com/oneafrikan/grid-fleet.git ~/.grid-fleet
mkdir -p ~/.local/bin
ln -s ~/.grid-fleet/bin/grid-fleet ~/.local/bin/grid-fleet
grid-fleet --version
```

- `~/.local/bin` must be on `PATH`.
- The symlink may point anywhere on `PATH`; the entry script resolves it back to the clone.

Try it without any setup (throwaway state dir, no ssh, removes its temp dir on exit):

```
scripts/try-local.sh [--no-view]
```

- Runs `collect` twice, pushes to the hub `local`, lists the inbox, then opens the view if a terminal is attached.
- Reads your real Claude directory read-only. Writes nothing outside its temp dir.

## Config

Path: `~/.config/grid-fleet/config.json` (`$XDG_CONFIG_HOME/grid-fleet/config.json` if set, or `$GRID_FLEET_CONFIG`). JSON, all keys optional except `schema`. Unknown keys are ignored; an unknown `schema` is an error.

```json
{
  "schema": 1,
  "host_name": "alpha",
  "account": "default",
  "hub": "fleet-hub",
  "interval_s": 600,
  "view": {"expected_hosts": ["alpha", "beta"], "refresh_s": 5, "ascii": false}
}
```

- `host_name`: how this machine appears. Default is the short hostname. Characters outside `A-Za-z0-9._-` become `_`; at most 64 characters.
- `account`: label for the Claude plan. Hosts sharing one plan use the same label, and hosts on different accounts must not share one: their figures would be mixed, and nothing detects it. The label is yours; it is not read from Claude. The hub shortens labels to 32 ASCII characters; `install --account` refuses anything longer or non-ASCII.
- `hub`: an ssh host alias from the spoke's own `~/.ssh/config`, or `"local"` on the hub itself. Required for `push`; `collect` and `view` work without it.
- `interval_s`: one of 300, 600, 900 (default 600). The hub calls a host stale after twice this.
- `view.expected_hosts`: host names that must appear; one with no snapshot shows `unknown (never reported)`.
- `view.refresh_s`: seconds between inbox checks (default 5).
- `view.ascii`: force ASCII glyphs.
- `statusline_original`: written by `install --statusline`. Do not edit it by hand.
- `install --apply` writes `interval_s`, `hub` and `account` (see `grid-fleet install`). You can still edit the file by hand. Other keys are left as they are, and `--uninstall` leaves these three in place.

## Quick start

### Spoke (any machine that runs Claude Code)

1. Install (above).
2. `grid-fleet install --hub <hub-alias> --interval 600` prints the plan: the config keys it would write and the timer files it would create. It changes nothing.
3. Read the plan, then run the same command with `--apply` and answer `y`. It writes the config, then installs the timer.
4. Optional check by hand: `grid-fleet collect` writes a snapshot and prints a one-line summary; `grid-fleet push` sends it to the hub.
5. Optional: `grid-fleet install --statusline` to capture Max-plan limits.

- On macOS, invoke the installer with the stock interpreter (`/usr/bin/python3 ~/.grid-fleet/bin/grid-fleet install ...`): the unit records the interpreter that ran it, and a Homebrew path can vanish on a version bump.
- When installing over ssh, make sure the directory containing `claude` (often `~/.local/bin`) is on `PATH` for that command: the unit records the `PATH` at install time, and without `claude` on it every tick reports `sessions` as `unknown`.
- Linux servers that should report while you are logged out need `loginctl enable-linger $USER`. `install` prints the note and never runs it.
- The alias must work without a prompt: `push` runs `ssh` with `BatchMode=yes` and `ConnectTimeout=10`. Use a key that needs no passphrase prompt (agent or unprotected key).
- A transient ssh transport failure (ssh exit 255, or the 60 s backstop timeout) is retried inside the same tick: up to 3 attempts, 5 s then 15 s apart, with the same snapshot bytes each time. Worst case is 200 s per push, under the shortest interval `install` accepts (300 s).
  - Not retried: a failure of the remote upload script (any other ssh exit status), a validation error, hub `local`.
  - Log lines: `push: delivered (ssh)`, `push: delivered (ssh, attempt 2 of 3)`, `push failed (ssh exit 255) after 3 attempts; local snapshot kept`.
  - A push that still fails exits non-zero and keeps the local snapshot. The next tick retries.

### Hub (the machine you watch from)

1. Install (above). The hub needs `sshd` only; spokes write into `~/.local/state/grid-fleet/inbox/<host>.json` (`$XDG_STATE_HOME/grid-fleet/inbox/` if set).
2. Run `grid-fleet view`.
3. If the hub is also a spoke, set `"hub": "local"` in its config. `push` then writes the inbox directly: no ssh to itself.

- The ssh upload writes to `$XDG_STATE_HOME/grid-fleet/inbox` (default `~/.local/state/grid-fleet/inbox`) as seen by a non-interactive ssh shell. `view` also honours `GRID_FLEET_STATE_DIR`. Both must resolve to the same directory, so leave `GRID_FLEET_STATE_DIR` unset on the hub unless you know the ssh shell sees the same path.
- `view` is read-only, opens no port and contacts no other machine.
- Troubleshooting: if hosts go grey in bursts, check the hub's network first, not grid-fleet. If you reach the hub through a Cloudflare tunnel, read `cloudflared`'s log on the hub for `failed to dial to edge with quic: timeout`.
  - Remedy: set `protocol: http2` in the tunnel's config (TCP instead of QUIC) and restart the service.

### Keys

- `q` or Ctrl-C: quit (terminal restored).
- `r`: re-read the inbox now.
- The view redraws on resize. Below 60x16 it shows "terminal too small". `NO_COLOR` is honoured. ASCII glyphs are used when the locale is not UTF-8 or `view.ascii` is true.

## `grid-fleet install`

```
grid-fleet install [--hub ALIAS] [--account LABEL] [--interval 300|600|900] [--apply] [--statusline] [--uninstall]
```

- Default: prints the plan (config changes, files, commands, interpreter, script, install-time `PATH`, log location) and changes nothing.
- `--hub ALIAS`: the hub's ssh host alias, or `local`. Written to the config as `hub`. Without it, the `hub` already in the config is used.
- `--account LABEL`: the account label (printable ASCII, at most 32 characters). Written as `account`. Without it, the config's `account` is used, else `default`.
- `--interval`: timer interval, written as `interval_s`. Without it, the config's `interval_s` is used, else 600. 120 and other values are rejected.
- `--hub` and `--account` are rejected (exit 2) with `--statusline` or `--uninstall`. `--interval` is rejected with `--statusline`.
- The plan has a `config:` block listing the before and after of `interval_s`, `hub` and `account`, and `all other config keys: unchanged`.
  - Without a usable hub the plan prints a warning and no `config:` block.
- `--apply`: needs a TTY and a `y` at the prompt. With no TTY it prints the plan, exits non-zero and changes nothing. A second run with the same inputs reports `nothing to change`.
  - With no hub known (neither `--hub` nor a stored `hub`) it exits 1 and changes nothing, before the prompt: a timer with no hub would fail every push.
  - Writes the config first, then installs the timer, so the first tick sees the right hub and interval.
  - The config write is atomic and keeps every other key. A new config file is created with `schema`, `host_name`, and the three keys (mode 0600); a config directory it has to create is mode 0700. `host_name` is added only when the file is created.
  - A config with invalid JSON, a non-object top level or an unknown `schema` is left untouched and install exits 1, plan mode included.
  - macOS: a user LaunchAgent, `~/Library/LaunchAgents/io.grid-fleet.timer.plist`.
  - Linux: a user systemd `grid-fleet.service` and `grid-fleet.timer` under `~/.config/systemd/user/`.
  - Each tick runs `collect` then `push`, with absolute interpreter and script paths and the `PATH` captured at install time.
  - No root. Linux headless boxes: install prints a `loginctl enable-linger` note and never runs it.
  - It only overwrites or removes files that carry its generated-file marker, and refuses to touch a symlink or a foreign file at its path.
- `--statusline`: wraps `statusLine.command` in `~/.claude/settings.json` (or `$CLAUDE_CONFIG_DIR/settings.json`) with the limits tap.
  - Prints the exact before and after of `statusLine.command` and what else is written.
  - Needs a TTY and a `y` to change `statusLine`. With no TTY it prints the diff, exits non-zero and changes nothing. Declining changes nothing.
  - A `statusLine` that already runs the tap is left unchanged, with no prompt and no TTY needed. That includes a `grid-fleet tap --` call written inline inside another command, for example in a quoted argument. Only the tap record is written.
  - grid-fleet can fail to see a running tap, for example when an apostrophe in a heredoc leaves it unable to split the command, or inside a larger command over 64 KiB. It then offers to wrap it again: read the before and after before confirming.
  - **Do not re-run it where the tap is hidden inside a wrapper script** (or a file or variable that holds the old command). grid-fleet cannot see it there, so it offers to wrap the script, and the tap would then run twice.
  - Records the settings file in the tap record, so `collect` can warn if the tap later disappears (see [Missing statusLine tap warning](#missing-statusline-tap-warning)).
  - Writes a byte-for-byte backup `settings.json.grid-fleet-backup-<UTC time>` first, then rewrites the file atomically. All other settings are kept.
  - Saves the original command in the grid-fleet config as `statusline_original`.
  - With no statusLine configured, it shows a tap with no original command and still asks.
  - `--statusline` and `--uninstall` are the only code paths that write `settings.json`. `collect` reads it (see below) and never writes it.
- `--uninstall`: unloads and removes the timer files grid-fleet created and restores `statusLine.command`. TTY and `y` required. It leaves `interval_s`, `hub` and `account` in the config.
  - The original command comes from the tap wrapper in that `settings.json`, not from `statusline_original` (one slot shared by every Claude directory using the config). If the two differ, the plan says so and the wrapper's is used.
  - A wrapper with no original command means the `statusLine` entry is removed (refused if it has keys other than `type` and `command`). If `statusline_original` is `""`, an empty command is restored instead.
  - Only a command that is the wrapper and nothing else (white space around it aside) is restored. The first word, the interpreter, is not checked. With another command, a pipe or redirect, a comment, a line break or a line continuation attached, it is not rewritten; where grid-fleet still sees the tap, it counts as a tap inside another command (below). Extra arguments are refused (next item).
  - A statusLine that is not wrapped, including one where a `#` before the wrapper comments the tap out, is left alone. Only the first `#` that opens a word is judged, so some other commented-out commands are still reported as a tap inside another command. An unreadable or invalid settings file, or a wrapper whose tail after `tap --` is neither empty nor `/bin/sh -c '<command>'`, is refused: statusLine unchanged, exit 1.
  - A restore writes a backup first, and sets `statusline_original` to null if it held the restored original.
  - A confirmed restore also removes the settings file from the tap record, so an intentional uninstall never warns.
  - With nothing to restore but the file still watched (the tap was replaced or removed), the plan says grid-fleet will stop watching it. That needs the same TTY and `y`, and changes only the record.
  - Declining, having no TTY or a refused restore leaves the record as it was.
  - If the tap call is inside another command, it is not rewritten. The plan says it is still running and must be removed by hand, and that the next `collect` watches the file again if it is `collect`'s own settings file. That last part holds only where `collect` can see the tap: not in a command over 64 KiB, or one it cannot split or misreads (see [Missing statusLine tap warning](#missing-statusline-tap-warning)).
- `--statusline --uninstall`: restores only the statusLine (and updates the record the same way).
- If the tap record cannot be written, `--statusline` and `--uninstall` print a fixed error and exit 1. A `statusLine` change already made stays in place. Fix the state directory and run the same command again.
- Exit codes: 0 ok or plan printed, 1 refused or failed, 2 bad usage (such as an invalid interval).

Limits capture:

- The tap passes its stdin to your original statusLine command unchanged and returns its stdout and exit code unchanged. Your environment is passed through.
- It records only per window `used_pct`, `resets_at` and `captured_at`, plus one file-level `captured_at` (the newest of the windows), to `limits.json` in the state dir (mode 0600). Capture times come from the host clock. It never stores the rest of the payload.
- A payload does not always replace what is stored: an idle session can redraw its statusLine with old figures. See the next section.
- `rate_limits` appear only for Pro/Max, and only after a session's first API response. Until then the view shows `unknown` for that window. It does not show 0%.

## Which limits figure is shown

Usage within one limit window is assumed only to rise, so for one reset time a lower figure is treated as stale, however recently it was sent. Each window (5h, 7d) is judged separately.

On one host (the tap):

- A lower percentage for the same `resets_at` is ignored. The stored figure keeps its `captured_at`.
- A window that has already reset never replaces a stored one that has not.
- Anything else in the payload is stored, including a lower figure with a different `resets_at`.
- Two taps running at the same instant are not locked against each other: the last writer wins, until the higher figure is reported again.

Across the hosts of one account (the view):

- A window that has not reset beats one that has.
- If the remaining captures have different reset times, the most recently captured one picks the reset time. Reset times must match exactly to count as the same.
- Among captures with that reset time, the highest percentage is shown.
- `as of <age> ago` is the age of the newest capture that reported the figure shown. Another host may have sent a lower figure more recently.

When a figure is too high:

- A real drop inside a window (for example after a plan change or a correction by the provider) is not shown until the window resets, or a capture with a different reset time arrives.
- To clear it sooner, delete `limits.json` from the state dir of every host that holds the figure. For a host that no longer pushes, delete its `<host>.json` from the hub inbox too. The hub sees the change at each host's next tick, and a cleared host reports no limits until one of its sessions sends them again.
- The figure comes back if a session that still holds it redraws its statusLine.
- A stored percentage far outside the normal range (above 1000) is never replaced for its reset time and shows as `unknown`; clear it the same way (`TODO.md` follow-up 57).

Mixed versions: the rule on one host needs that spoke updated, and the rule across hosts needs the hub updated. Either order works. An older hub still shows the most recently captured snapshot.

## Missing statusLine tap warning

Another tool can replace `statusLine.command`, and limits capture then stops without any sign. `collect` checks for that.

- What is watched: the settings files listed in `statusline-taps.json` in the state dir (local only, mode 0600). Each is checked wherever it is, whatever Claude directory the timer's environment points at.
- The tap counts as present when `grid-fleet tap --` is written in `statusLine.command`, at the start or inline (quoted up to three levels deep). Shell operators and redirects may touch it (`tap --;true`). Text after a `#` comment does not count. The check does not read text exactly as a shell does: after a carriage return, inside backquotes or right after the `)` of a substitution it can take a running call for a comment, and a command it cannot split (an apostrophe in a heredoc can cause that) counts as having no tap.
- If it is gone from any watched file (or the file or its `statusLine` is gone), the snapshot gets the warning `statusLine tap missing`, and the hub view shows that line under the host's row. Stale hosts show nothing.
- If a watched file cannot be checked (invalid JSON, unreadable, not a regular file, over 1 MiB, or a command over 64 KiB that mentions `grid-fleet`), the warning is `statusLine tap check failed`. It is in the snapshot only; the view does not show it.
- Nothing is repaired for you. To put the tap back, run `grid-fleet install --statusline`. To stop watching, run `grid-fleet install --statusline --uninstall` and confirm. For a non-default Claude directory, set `CLAUDE_CONFIG_DIR` (or `GRID_FLEET_CLAUDE_DIR`) for that command; the record file lists the watched paths.

False positives:

- A wrapper script, file or variable that calls the tap indirectly is not followed, so it warns although limits still flow. The way out is to stop watching. That host's file is then unwatched until the tap is visible in `settings.json` again. Do not re-run `install --statusline` there: the tap would run twice.
- Removing the tap by hand warns too. Stop watching to clear it.

Not detected:

- A tap that is written in the command but broken (for example it points at a moved or deleted clone).
- A tap that is only mentioned and never runs, for example after `echo` or `||`, or inside a quoted message. The check reads the text and runs nothing.
- Project-level, local or managed settings files that override the user-level `statusLine`.

When watching starts:

- `install --statusline` records the file.
- `collect` records the settings file of its own Claude directory when it sees the tap there. If the tap stays written inline in that file after you stop watching, the next `collect` records it again.
- For installs made before this warning existed: with no record file at all and a non-empty `statusline_original` in the config, `collect` assumes its own settings file had the tap, so a tap that was already lost warns on the first run after upgrading.

Limits of that inference:

- A lost tap is not detected where there is no saved original, such as a tap installed where there was no `statusLine`. Re-running `install --statusline` fixes the host and records it.
- With several Claude directories, or an earlier install only in a non-default one, it can watch a file that never had the tap. Stop watching that file.
- With several Claude directories, running install or uninstall for one of them before the first `collect` after upgrading creates the record, and the others are then not inferred. An intact tap there is still picked up when `collect` runs against that directory; otherwise re-run `install --statusline` for it.
- Deleting the state dir deletes the record. An intact tap is recorded again; the inference above also applies again.

## Environment overrides

- `GRID_FLEET_CONFIG`: config file path.
- `GRID_FLEET_STATE_DIR`: state dir (`snapshot.json`, `offsets.json`, `limits.json`, `statusline-taps.json`, `inbox/`). Default `$XDG_STATE_HOME/grid-fleet` or `~/.local/state/grid-fleet`.
- `GRID_FLEET_CLAUDE_DIR`: Claude directory that holds `projects/`. Falls back to `CLAUDE_CONFIG_DIR`, then `~/.claude`.
- `GRID_FLEET_CLAUDE_BIN`: the `claude` executable. Default `claude` on `PATH`.
- `GRID_FLEET_NOW`: fixed epoch seconds for the clock (tests).
- `NO_COLOR`, `XDG_CONFIG_HOME`, `XDG_STATE_HOME` are honoured.

## Architecture

- Every machine ("spoke") runs `collect` then `push` on a 5, 10 or 15 minute timer.
- `collect` writes one snapshot JSON, summing token usage incrementally from local Claude logs.
- `push` sends it over plain `ssh` (stdin to a small POSIX sh script) to a hub, identified by an ssh host alias. The hub renames the upload into place only if it arrived complete.
- The hub needs only `sshd`: no server, no database, no open port.
- `view` runs on the hub, reads the inbox and draws the dashboard with curses.
- Limits come from the optional statusLine tap, which chains to your existing statusLine.

Details: [`design.md`](openspec/changes/archive/2026-11-05-fleet-tracer-bullet/design.md), [`tasks.md`](openspec/changes/archive/2026-11-05-fleet-tracer-bullet/tasks.md), current specs in [`openspec/specs/`](openspec/specs/).

## Claude Code versions

- The collector depends on Claude Code's on-disk layout, which is undocumented.
- Tested version list: 2.1.304, 2.1.305, 2.1.311, 2.1.318, 2.1.333 and 2.1.336 (the versions the layout and `claude agents --json` were verified on).
- Any other version still collects. The snapshot gets a warning `claude <version> not in tested versions`. The warning is in `snapshot.json` and the pushed snapshot; the view does not display it (the only warning it shows is `statusLine tap missing`).
- If `claude` is not found (it is often missing from the PATH of a non-interactive shell), `sessions` is `unknown` and the snapshot carries a warning. Put `claude` on the `PATH` before running `install`, or set `GRID_FLEET_CLAUDE_BIN`.

## Privacy

What leaves each machine, in every snapshot pushed to the hub:

- Host name and account label (both set by you).
- Session counts: busy, waiting, idle, other, total.
- Token totals: output, input, cache-creation and cache-read, for 24 hours, 7 days and per UTC day.
- Subagent type names with invocation counts and output tokens, for the last 7 days. That includes the built-in type names AND any custom agent type names you have defined. A custom name can carry project or customer wording. grid-fleet does not filter these. If that matters to you, rename or avoid sensitive agent names.
- Limits: used percentage and reset time for the 5-hour and 7-day windows, and when each was captured.
- The Claude Code version, the collection time and interval, and short warning strings that contain no paths and no transcript text. That includes the two fixed strings `statusLine tap missing` and `statusLine tap check failed`, with no path, count or command text.

What never leaves the machine, in any snapshot, whatever the config:

- Working directories.
- Session names.
- Project directory names.
- Session ids.
- Transcript text.

- There is no opt-in in v1 to send more.
- Transcripts are read for `type`, `message.id`, `message.usage` and `timestamp` only; subagent meta files for `agentType` only. Nothing else is stored or logged.
- Local-only files: `offsets.json` is keyed by transcript paths under your Claude projects directory, so it does contain project directory names and session ids. It stays in the local state dir and is never sent.
- `statusline-taps.json` is local only too: it holds the paths of the settings files being watched. It is never sent.
- To check the tap, `collect` reads the watched `settings.json` files and the one in its own Claude directory. Only `statusLine.command` is examined; no part of the file is stored, logged or sent.
- Nothing is sent anywhere except to the hub you configure.

## Security model

Documented, not enforced, in v1.

- Spokes push over ssh. The hub account runs an upload command that the spoke chooses.
  - Use a DEDICATED, UNPRIVILEGED account on the hub for this, not your normal login.
  - Use a separate ssh key per spoke, so one machine can be revoked without touching the rest.
- The hub trusts the file name, not the sender. Any spoke can write any host's row, including `beta`'s. Treat every spoke as trusted.
- The hub only reads its own inbox and opens no port. `view` is read-only.
- `install` writes user-level timers only. No root.
- `install --statusline` edits `statusLine.command` only after you confirm the exact diff. `settings.json` can hold secrets, and `install` leaves a byte-for-byte backup of it next to the original. Protect (or delete) those backups.
- `collect` opens `settings.json` read-only on every tick to check the tap. It never writes it.
- The tap makes no network calls and reads no credentials, tokens or Keychain. It runs on every statusLine refresh and never blocks on anything remote.
- `push` relies on your own ssh configuration and agent. grid-fleet stores no keys, passwords or tokens.
- Standard library only, no third-party dependencies.

## Development

- Tests: `/usr/bin/python3 -m unittest discover -s tests` on macOS (stock 3.9, not a Homebrew `python3`); `python3 -m unittest discover -s tests` on Linux.
- `CLAUDE.md` holds the constraints for working on the code.

## Related

- [the-grid](https://github.com/oneafrikan/the-grid): a related agent toolkit. grid-fleet is independent of it and does not depend on it.

## Acknowledgements

The statusLine tap design (chain to the existing statusLine command, pass the environment and exit code through unchanged) was inspired by how [Orca](https://www.onorca.dev/)'s statusLine hook works.

## Licence

MIT. See `LICENSE`.
