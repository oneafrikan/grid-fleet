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

The maintainer reviewed this change on 2026-12-04 and accepted every recommendation (R1-R6, open question 6) and settled R7. The specs are written to these decisions.

### R1. "Previously installed" is an explicit record in the state directory

Decided: the record is a local file in the state directory, not a config key: `<state_dir>/statusline-taps.json`, `{"schema": 1, "settings": ["<absolute settings.json path>"]}`, mode 0600, atomic write.

- Stores paths because the timer environment may resolve a different Claude directory from the installing shell.
- A list, so several Claude directories are each watched.
- An empty list is meaningful: it blocks inference (R2).
- Writers: `install --statusline` (add), `--uninstall` (remove), `collect` (add on observation).
- A present but unusable file counts as empty with no inference, and is rewritten on the next observation.

Alternatives:
- A config key. It survives a state-directory wipe, but `collect` would start writing the user's config, and the install-timers scenario "Uninstall keeps the config keys" would need modifying.
- Reusing `statusline_original`. Rejected for the reasons in Context.
- Looking for settings backup files. Rejected: restore also makes backups, and detection should read `settings.json` only.

Cost of this decision: deleting the state directory forgets the record. An intact tap is re-adopted at the next tick; a tap already lost is not.

### R2. Earlier installs: adopt on sight, infer once from the saved original

Decided: earlier installs are adopted on sight, and taps lost before this change are inferred from a non-empty `statusline_original`.
- Tap present in the current Claude directory: record it.
- No record file at all and `statusline_original` is a non-empty string: record the current settings file, so an already-lost tap warns on the first tick after upgrade.
- Never infer from `limits.json`: it also remains after an intentional uninstall.

Limitations (accepted, to stay documented):
- Not detected: a host with no saved original, such as a tap installed where there was no statusLine and lost before the upgrade. Re-running `install --statusline` fixes the host and records it.
- Possible false positive: the inference can watch a file that has no tap when there are several Claude directories or only a non-default one (see Risks).

### R3. What counts as present

Decided: split `statusLine.command` into shell words and look for a word with basename `grid-fleet` followed by `tap` and `--`; repeat inside any word that itself contains whitespace, to a small fixed depth. A command that cannot be split counts as missing.

- This is looser than the install/restore recogniser, which only accepts the wrapper at the head. The writing paths keep the strict one; do not loosen them. Amended by R9 for one no-op decision in `install --statusline`.
- Covers wrappers that carry the tap inline.
- Does not cover indirect chaining: a wrapper script, file or variable that holds the old command. Those warn although limits still flow (false positive, accepted).
- Way out for a false positive: `grid-fleet install --statusline --uninstall`, confirm "stop watching". That host is then unwatched until the tap is visible in `settings.json` again.

Alternatives:
- Follow script files. Rejected: reads arbitrary files and still guesses.
- Suppress while `limits.json` is being refreshed. Rejected for now: a state directory shared by several Claude directories hides a real loss, plans without `rate_limits` never capture, and an idle host would flap.

### R4. Detection only reads

Decided:
- Reads the recorded file only if it is a regular file; catches decode, parse and recursion errors.
- Takes `statusLine.command` from the parsed object and drops the rest. `settings.json` can hold secrets.
- Never writes `settings.json`. Repair stays a human running `install --statusline`, with its existing diff and confirmation.
- Lives in a new module (for example `grid_fleet/tapwatch.py`) that does not import `install`. The tap's import set is unchanged.

Decided: the implementation bounds added while building R4 (accepted by the maintainer on 2026-12-04):
- A settings file over 1 MiB, a record over 64 KiB, and a command over 64 KiB that mentions `grid-fleet` are not parsed: "check failed" (record: unusable). The command is split again at every level of quoting, so its size is bounded.
- Numbers in the settings file are skipped, not converted: a megabyte of digits takes seconds to convert.
- Quoted words are opened to 3 levels below the command itself (R3's fixed depth).

### R5. Surfacing: fixed warning string, no schema change

Decided: fixed warning strings in the snapshot `warnings`; the snapshot schema is unchanged.
- `collect` appends the literal `statusLine tap missing` (or `statusLine tap check failed`) to `warnings`.
- The hub reader turns an exact match of the first into a boolean on the host state. Schema stays 1.
- Old hubs ignore it; new hubs show nothing for old spokes.
- The string is therefore a wire contract: one shared constant, never reworded without a compatibility plan.

Alternative: a new top-level snapshot field (`statusline_tap`). Cleaner to consume, but changes the "Snapshot content" requirement for one boolean.

No count, path, directory label or command text in either warning.

### R6. View placement: a line under the host row

Decided: a line `  statusLine tap missing` under the affected host's row, fresh hosts only, warning colour.

- The fault is per host. The limits strip is per account and can look healthy because another host feeds it.
- Costs one row per affected host.
- Stale hosts show nothing, matching the rule that stale rows carry no metrics.

Alternatives: a line in the limits strip naming hosts (needs width handling and strip rows), or a footer count (does not say which host).

### R7. An already-wrapped statusLine is recorded without a terminal

Decided: `install --statusline` that finds statusLine already wrapped records the settings file even with no interactive terminal, without a prompt. It writes only grid-fleet's own record.
- This path already returns before the terminal check, exits 0 and changes nothing (`_statusline_install` in `grid_fleet/install.py`).
- "Left as is when there is no terminal" applies only to steps that need confirmation: an install that changes statusLine, and any uninstall.
- "Already wrapped" keeps the strict recogniser (wrapper at the head of the command), per R3. Amended by R9: an inline tap call counts too.

### R8. A tap whose script no longer exists does not warn

Decided: not in this change. Presence is judged from the command text only (R3).

### R9. An inline tap counts as already wrapped

Decided: `install --statusline` treats a statusLine that already carries an inline tap call (one the R3 presence check can see) as already wrapped: no re-wrap, it only records.
- Without this, re-running install on a chained command that collect reports healthy would wrap it again and run the tap twice.
- Amends the R3 and R7 wording about the strict recogniser for this one no-op decision only.
- Restore and uninstall keep the strict recogniser. Nothing that rewrites or restores a command is loosened.
- A tap hidden inside a wrapper script cannot be seen: install offers to wrap it, which would run the tap twice. README says not to re-run `install --statusline` there.

### R10. Install before the first collect ends inference

Decided: accepted, documented as a limitation. With several Claude directories, an install or uninstall run before the first post-upgrade collect creates the record, which blocks inference (R2) for the other directories.

### R11. A record that cannot be written fails install

Decided: if `install` (including uninstall) cannot write the record, it prints a fixed error without paths beyond what install already prints, exits non-zero and leaves any statusLine change already made in place.
- Applies on the no-terminal already-wrapped path too.
- Differs from `collect`, where a record write failure never fails the run.

### R12. The command is cut into words the way a shell cuts it

Decided: accepted by the maintainer on 2026-12-04. Added from release-gate findings; refines how R3 splits, not what it looks for.
- Operators, redirects, parentheses, backquotes and newlines end a word even with no white space around them. Without this, `tap --;true` read as missing and install offered to wrap it a second time.
- Text after an unquoted `#` at the start of a word is a comment and does not count, at every level of quoting. A `#` inside a word is ordinary text.
- `shlex` does neither of these both correctly, so `tapwatch` has its own small splitter. Nothing is expanded or executed.
- The check stays textual: a call that is only mentioned (after `echo` or `||`, in a quoted message) still counts, so a tap lost that way is not reported.

### R13. Short of rows, the in+cache line gives way

Decided: accepted by the maintainer on 2026-12-04. Added from a release-gate finding; adjusts the row cost in R6.
- When the hosts table would be truncated, each affected host drops its muted in+cache line. Figures and warning stay together.
- Without this, 60x16 with two accounts and both hosts warned showed no host row at all, and drew the subagent panel under the truncated table.
- A host with token figures then costs no more rows than before the warning. One without an in+cache line has nothing to give up and still costs one more.

### R14. Only a command that is the wrapper is rewritten

Decided: fix the code, not the spec wording (maintainer, 2026-12-04). The strict recogniser also accepted text stuck to the wrapper (`x;<wrapper>`, `<wrapper>>log`) and a commented-out wrapper, and a restore then replaced the whole command.

Implementation, added while fixing (QA and security both passed it after one fix round; signed off by the maintainer on 2026-12-04, with `TODO.md` follow-ups 53, 55 and 56 left for later):
- The strict recogniser requires one shell command: nothing but words and blanks outside quotes (`tapwatch.is_one_command`, the same cutting pattern as R12). White space around the whole command is ignored. This replaces "wrapper at the head" in R3 and R9.
- Everything else with a tap in it takes the inline path (R9): no re-wrap, no rewrite, the fixed uninstall text. A wrapper with a command appended by hand moves there from the "NOT restored" refusal, so uninstall now exits 0 and can stop the watch.
- A wrapper that is one command but has a tail grid-fleet does not write is still refused.
- The first word (the interpreter's place) is still not checked: a hand-written `<other word> <grid-fleet> tap --` is restored over (TODO follow-up 53).
- A wrapper that a comment certainly hides is no tap: install offers to wrap it. Only the first unquoted `#` that opens a word is judged, and judgement stops at an opening parenthesis or a backquote (not at an unmatched `)`). So some commented-out commands still count, such as an interpreter and `#<script> tap --` on two comment lines.
- The inline path gives no "wrapper script does not exist" warning, so glued forms that used to get it no longer do.
- Fix round: a command whose second to fourth words are the wrapper's counts as having a tap unless `tapwatch.comment_hides_tap` is certain a comment hides the call. The presence check alone said no for text it cannot cut, where it misreads a `#` (after a carriage return, inside backquotes) and over the R4 bound, and install then offered to wrap a running tap again. This errs towards leaving a command alone, with one known exception (TODO follow-up 55): a commented-out wrapper followed by a live one the presence check cannot see is offered a wrap.
- Cost: for a command counted only that way, `collect` still reports missing (or check failed), and the uninstall text's "the next collect resumes watching" is not true (TODO follow-ups 44, 45).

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

None. Answered by the maintainer on 2026-12-04:

1. Record location: state-directory file (R1).
2. Already-lost taps: infer from `statusline_original` (R2).
3. Indirect wrappers: accept the false positive, with "stop watching" (R3).
4. Placement: line under the host row, fresh hosts only (R6).
5. Snapshot: fixed warning strings, no new field (R5).
6. Deleted tap script: no warning in this change (R8).
