## Context

See `proposal.md` for motivation. Current state relevant to the approach:

- `install --statusline` rewrites `statusLine.command` to `<python> <script> tap -- /bin/sh -c '<original>'` and saves the original in the config slot `statusline_original`.
- That slot is not a reliable "installed" flag:
  - It is `null` after installing where there was no statusLine.
  - It is one slot shared by every Claude directory using the config.
  - A restore clears it only when it equals the restored original. An uninstall with nothing to restore leaves it alone.
- `limits.json` survives uninstall, and is never written on plans without `rate_limits`.
- The timer unit records only `PATH`, so a timer-run `collect` does not see a `CLAUDE_CONFIG_DIR` that was set in the installing shell.
- `collect` puts fixed strings in `warnings`. The view displays none of them.
- `push` imports `snapshot`, and `install` imports `push`, so `snapshot` cannot depend on `install`.

## Goals / Non-Goals

**Goals:**
- A lost tap is visible on the hub within one timer tick.
- An uninstall done through grid-fleet never warns.
- No new write path to `settings.json`.

**Non-Goals:**
- See `proposal.md`. Design-level addition: no history of when the tap vanished and no heuristics over capture age or file mtimes.

## Decisions

Every item below is a recommendation awaiting human review. The specs are written to these recommendations. Nothing is marked as decided yet; the repo convention (`Decided:`) is applied once the open questions are answered.

### R1. "Previously installed" is an explicit record in the state directory

Recommended: `<state_dir>/statusline-taps.json`, `{"schema": 1, "settings": ["<absolute settings.json path>"]}`, mode 0600, atomic write.

- Stores paths because the timer environment may resolve a different Claude directory from the installing shell.
- A list, so several Claude directories are each watched.
- An empty list is meaningful: it blocks inference (R2).
- Writers: `install --statusline` (add), `--uninstall` (remove), `collect` (add on observation).
- A present but unusable file counts as empty with no inference, and is rewritten on the next observation.

Alternatives:
- A config key. It survives a state-directory wipe, but `collect` would start writing the user's config, and the install-timers scenario "Uninstall keeps the config keys" would need modifying.
- Reusing `statusline_original`. Rejected for the reasons in Context.
- Looking for settings backup files. Rejected: restore also makes backups, and detection should read `settings.json` only.

Cost of the recommendation: deleting the state directory forgets the record. An intact tap is re-adopted at the next tick; a tap already lost is not.

### R2. Earlier installs: adopt on sight, infer once from the saved original

Recommended:
- Tap present in the current Claude directory: record it.
- No record file at all and `statusline_original` is a non-empty string: record the current settings file, so an already-lost tap warns on the first tick after upgrade.
- Never infer from `limits.json`: it also remains after an intentional uninstall.

Not covered: a tap installed where there was no statusLine and lost before the upgrade. Re-running `install --statusline` fixes the host and records it.

### R3. What counts as present

Recommended: split `statusLine.command` into shell words and look for a word with basename `grid-fleet` followed by `tap` and `--`; repeat inside any word that itself contains whitespace, to a small fixed depth. A command that cannot be split counts as missing.

- This is looser than the install/restore recogniser, which only accepts the wrapper at the head. The writing paths keep the strict one; do not loosen them.
- Covers wrappers that carry the tap inline.
- Does not cover indirect chaining: a wrapper script, file or variable that holds the old command. Those warn although limits still flow (false positive).
- Way out for a false positive: `grid-fleet install --statusline --uninstall`, confirm "stop watching". That host is then unwatched until the tap is visible in `settings.json` again.

Alternatives:
- Follow script files. Rejected: reads arbitrary files and still guesses.
- Suppress while `limits.json` is being refreshed. Rejected for now: a state directory shared by several Claude directories hides a real loss, plans without `rate_limits` never capture, and an idle host would flap.

### R4. Detection only reads

- Reads the recorded file only if it is a regular file; catches decode, parse and recursion errors.
- Takes `statusLine.command` from the parsed object and drops the rest. `settings.json` can hold secrets.
- Never writes `settings.json`. Repair stays a human running `install --statusline`, with its existing diff and confirmation.
- Lives in a new module (for example `grid_fleet/tapwatch.py`) that does not import `install`. The tap's import set is unchanged.

### R5. Surfacing: fixed warning string, no schema change

Recommended:
- `collect` appends the literal `statusLine tap missing` (or `statusLine tap check failed`) to `warnings`.
- The hub reader turns an exact match of the first into a boolean on the host state. Schema stays 1.
- Old hubs ignore it; new hubs show nothing for old spokes.
- The string is therefore a wire contract: one shared constant, never reworded without a compatibility plan.

Alternative: a new top-level snapshot field (`statusline_tap`). Cleaner to consume, but changes the "Snapshot content" requirement for one boolean.

No count, path, directory label or command text in either warning.

### R6. View placement: a line under the host row

Recommended: `  statusLine tap missing` under the affected fresh host, warning colour.

- The fault is per host. The limits strip is per account and can look healthy because another host feeds it.
- Costs one row per affected host.
- Stale hosts show nothing, matching the rule that stale rows carry no metrics.

Alternatives: a line in the limits strip naming hosts (needs width handling and strip rows), or a footer count (does not say which host).

## Risks / Trade-offs

- [Indirect wrapper warns forever] -> documented "stop watching" command (R3).
- [Tap removed by hand warns] -> intended; same command clears it.
- [False inference: with several Claude directories, a stale `statusline_original`, or a pre-upgrade install only in a non-default directory, R2 can watch a file that has no tap] -> warns once per tick until `--statusline --uninstall` is confirmed for that directory.
- [Pre-upgrade tap in a non-default directory is not adopted by the timer] -> re-run `install --statusline` with that directory selected; it records without changing anything.
- [Warning hidden when the hosts table is truncated] -> accepted; the "more hosts not shown" notice already applies.
- [Tap present but pointing at a deleted clone is reported healthy] -> out of scope; `install --statusline` already reports it.
- [`collect` racing an uninstall could re-add an entry] -> tiny window; re-running the uninstall clears it.
- [A new reader of a file that can hold secrets] -> R4, fixed strings, leak test, security review.

## Migration Plan

- Update the clone on each machine; the existing timer runs the new code. No re-install needed.
- Hub and spokes can be updated in any order. The line appears once both are updated.
- First tick after upgrade may warn on hosts whose tap is already gone: that is the point.
- Rollback: check out the previous version. The record file is ignored and can be deleted.

## Open Questions

These are for the human, before implementation. An answer other than the recommendation changes the specs and tasks.

1. Record location (R1): state-directory file (recommended) or config key?
2. Already-lost taps (R2): infer from `statusline_original` (recommended), or no inference and rely on re-running `install --statusline`?
3. Indirect wrappers (R3): accept the false positive with "stop watching" (recommended), or also suppress when captures keep arriving?
4. Placement (R6): line under the host row, fresh hosts only (recommended), or limits strip or footer?
5. Snapshot (R5): exact warning string (recommended) or a new snapshot field?
6. Should a visible tap whose script no longer exists also warn? Recommended: not in this change.
