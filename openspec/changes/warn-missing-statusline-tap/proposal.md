## Why

An installed statusLine tap can disappear from Claude Code's `settings.json` without anyone noticing, and limits capture then stops silently. This has happened on real machines for about a month: in one case another tool's installer replaced `statusLine.command` with its own hook, in another the cause is unknown.

## What Changes

- grid-fleet remembers locally which `settings.json` files it installed the tap into. `install --statusline` records one; `--uninstall` forgets it, so an intentional uninstall never warns.
- `collect` checks each recorded file (read-only) and adds the fixed warning `statusLine tap missing` to the snapshot when the tap is no longer in `statusLine.command`.
- Installs that predate this change are picked up by `collect`: from an intact tap, or, for an already-lost tap, from the saved `statusline_original`.
- `view` shows `statusLine tap missing` under the affected host's row.
- No repair: the user re-runs `grid-fleet install --statusline`, or `grid-fleet install --statusline --uninstall` to stop watching.
- No snapshot schema change and no breaking change.

## Non-goals

- Writing, repairing or re-wrapping `settings.json` automatically.
- Naming what replaced the tap, or why.
- Following script files or other indirection to prove a wrapper still reaches the tap.
- Checking project-level, local or managed settings files that can override the user-level statusLine.
- Detecting a tap that is present but broken (for example one pointing at a moved clone).
- Warning about stale or never-captured limits (a plan without `rate_limits` is not a fault).
- Displaying other snapshot warnings in `view`.
- Any change to the tap itself (its per-refresh overhead stays as it is).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `limits-capture`: adds missing-tap detection by `collect`, its privacy limits, and adoption of earlier installs.
- `install-timers`: adds the record of where the tap is installed, written by `install --statusline` and cleared by `--uninstall`.
- `hub-view-tui`: adds the per-host missing-tap line.

## Impact

- Code: a new small module for the record and the check; `grid_fleet/snapshot.py`, `grid_fleet/install.py`, `grid_fleet/hub.py`, `grid_fleet/view.py`; tests.
- New local-only state file holding settings file paths. It is never pushed.
- `collect` starts reading `settings.json`, which can hold secrets: only `statusLine.command` is examined and none of it is stored or sent. Needs a security review.
- Snapshot: one more possible string in `warnings`; `schema` stays 1.
- Docs: `README.md` (warnings, privacy, install and uninstall behaviour), `CLAUDE.md`.
- No new dependencies. Python 3.9 stdlib.
