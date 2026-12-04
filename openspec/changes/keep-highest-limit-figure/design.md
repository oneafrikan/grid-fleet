## Context

See `proposal.md` for the observation and the unverified hypothesis.

How a figure travels today, from the code at `fe21a88`:

| Step | Where | Behaviour |
|---|---|---|
| Tap | `_merge` in `grid_fleet/limits.py` | A window present in the payload replaces the stored one, whatever its percentage or `resets_at`. An absent window is carried while unexpired. `captured_at` is set to now on every write. |
| Collect | `read_limits`, `_clean_window` | Copies `captured_at` and, per window, `used_pct` and `resets_at`. Other keys are dropped. |
| Hub | `_pick_window` in `grid_fleet/hub.py` | Per window and account, takes the value with the greatest `limits.captured_at`. Expiry is applied after the choice. Percentage is not compared. |
| View | `_limit_row` in `grid_fleet/view.py` | Prints what the hub chose; `as of <age>` comes from the chosen snapshot's `captured_at`; dim when over 1 h. |

Confirmed on 2026-12-04 by calling `_merge` and `build_limits` with synthetic values (no file or state directory touched):
- Tap: stored 13%, payload 6%, same `resets_at`: 6% is stored with `captured_at` = now.
- Tap: stored unexpired window, payload with an expired one: the expired one is stored.
- Hub: 13% captured 2 s before 6%, same `resets_at`: 6% is shown.
- Hub: an unexpired 13% and a newer expired capture: `unknown` is shown.
- Hub: an extra `captured_at` key inside a window is ignored.
- Collect reader: an extra key inside a window is dropped.

The single-host overwrite follows from the tap behaviour. It has not been observed separately on a real machine.

Assumption, unverified: within one window of one account, the used percentage only rises unless the provider changes something.

## Goals / Non-Goals

**Goals:**
- A lower figure for the same window and reset time never replaces a higher one, on one host or across hosts.
- The age shown beside a figure is true for that figure.
- Hosts on older and newer code keep working together.

**Non-Goals:** see `proposal.md`.

## Decisions

Only R1 is decided. R2-R10 are proposals; each names the open question that settles it. The specs are written to the proposals.

### R1. Highest percentage among captures sharing a reset time

Decided: among captures sharing a reset time, show the highest percentage (maintainer, 2026-12-04).

This replaces "the greatest `captured_at` wins" from the archived design ("Limits across hosts") for captures that share a reset time. Stale hosts still contribute.

### R2. The rule lives in the tap and in the hub (Q1)

Proposed: apply it in both places.
- Hub only is not enough: the tap overwrites `limits.json`, so the higher figure is gone before `collect` reads it, and the hub keeps one snapshot per host.
- Tap only is not enough: two hosts keep separate files.
- `collect` and `view` need no rule: one copies, the other renders.

Alternatives:
- Hub keeps history. Rejected: `view` must not write, and the receiving side is a shell script.
- Highest percentage regardless of reset time. Rejected: a new window could never show less than the old one.

### R3. One rule, applied per window

Proposed: `five_hour` and `seven_day` are judged separately (Q2). For one window:

1. If any candidate is unexpired (`resets_at` after now), expired ones are out (Q4).
2. The reset time in force is that of the most recently captured remaining candidate (Q3).
3. Among candidates with exactly that reset time (Q5), the highest percentage wins.

- In the tap the candidates are the stored window and the payload's window, and the payload is by definition the most recently captured.
- In the hub the candidates are one window from each host of the account.
- The tap judges expiry on the host clock, the hub on the hub clock.
- The tap and the hub do not share code for this: the tap is a two-value comparison on a hot path with a fixed import set.

### R4. Per-window `captured_at` (Q2)

Proposed: each window carries `captured_at`, the host time of the newest payload that reported the stored percentage or set it.
- Payload higher, or a different reset time, or equal: the window takes the payload's figure and `captured_at` = now.
- Payload lower for the same reset time: stored percentage and its `captured_at` both stay.
- Window carried forward because the payload lacks it: it keeps its `captured_at`. This closes TODO follow-up 22.
- A stored time later than now (clock stepped back) is cut to now, so a kept window cannot stay future-dated and be ignored by the hub.
- A stored window without the key (older file) inherits the file's `captured_at`.

Why it is needed: with one file-level time, a kept higher figure would either be stamped now (a false age) or hold back the age of the other window.

### R5. `as of` is the age of the figure shown (Q6)

Proposed: the age is that of the newest capture reporting the percentage shown for the reset time in force.
- It can be older than other captures of the same window that reported less.
- The existing dimming over 1 h then applies to the figure's own age.
- No view code changes: the hub already hands the view one age per window.

### R6. Legitimate decreases and wrong high values (Q7)

Proposed: no automatic override. A high figure for a reset time stays until:
- the window resets (at most 5 hours or 7 days), or
- a capture with a different reset time arrives, or
- someone deletes `limits.json` from the state directory of each host holding it, and, for a host that no longer pushes, its `<host>.json` from the hub inbox.

A deleted figure comes back if a session that still holds it redraws its status line.

Alternatives:
- A time limit after which a lower figure wins. Rejected: it brings the observed fault back whenever the higher figure is not re-reported in time.
- A reset command. Rejected for now: more surface for a case not yet seen.

### R7. Shared account labels (Q8)

Proposed: no detection. One label must mean one account; document it.
- Different accounts will normally have different reset times, so the newest capture picks which account is shown, as today.
- If two accounts under one label share a reset time exactly, the higher one now shows steadily instead of alternating.

### R8. Wire and file compatibility (Q9)

Proposed: `schema` stays 1 for `limits.json` and the snapshot. The per-window `captured_at` is optional everywhere. `limits.captured_at` stays and equals the newest window capture time in the file.

| Spoke | Hub | Result |
|---|---|---|
| old | new | Hub uses `limits.captured_at` for each window. A low figure from the old spoke loses to a higher one from another host. The old spoke's own overwrite remains. |
| new | old | Old hub ignores the new key and still picks by `limits.captured_at`. The spoke's own figure is protected, but when only the other window was updated the old hub shows the kept figure with that newer age. |
| new | new | Full fix. |
| rolled back | any | The old reader drops the new key and rewrites the file without it. |

- A new top-level or nested schema number was rejected: older hubs skip unknown snapshot schemas, and the older reader rejects an unknown `limits.json` schema.
- A hub reader treats a window `captured_at` that is not a usable number as absent, and ignores a window dated more than 5 minutes ahead of its clock.

### R9. Simultaneous taps (Q10)

Proposed: no lock. The read, merge and rename stay unlocked, so two taps at the same instant are still last-writer-wins and can lose a higher figure until it is reported again. The guarantee in the spec covers captures that do not overlap.

### R10. `resets_at` equality (Q5)

Proposed: exact comparison (the tap compares the stored number, the hub the whole seconds it already uses). One real observation shows two hosts with identical weekly values. Whether the 5-hour value, or a value from a much older response, is always identical is unverified; task 1.3 checks what can be checked.

## Relation to other changes

- `warn-missing-statusline-tap` is unarchived and touches the same two capabilities. Its deltas only add requirements ("Missing tap detection", "Detection is read-only and private", "Earlier installs are recognised", "Missing tap is shown"). This change modifies "Slice-only atomic capture" and "Limits shown once per account" and adds differently named requirements. No requirement appears in both, so either archive order should apply cleanly.
- Its code is already on `main`; this change builds on it and does not wait for its archive.
- Interaction: a host that has lost its tap keeps sending its last `limits.json`. Its figure can now win for a shared reset time until that window resets. That is right while usage only rises, and is one more case for R6 after a real decrease.
- This delta was written against `openspec/specs/` at `fe21a88`. Any other change that modifies either requirement before this one is archived must be reconciled by hand.

## Risks / Trade-offs

- [The rule is biased high] -> after a real decrease, any old session or file holding the high figure keeps it until reset (R6).
- [A single bogus high value sticks] -> same ways out; today the next capture would replace it.
- [`resets_at` differs by seconds between captures of one window] -> the rule does not apply and behaviour is as today (R10).
- [A stale session sends an older, still unexpired reset time] -> it is the newest capture, so it wins until the next current one. Only possible if a reset time moved before the old one passed; unobserved.
- [A host clock that is wrong] -> a window can be judged expired or unexpired differently on host and hub; the existing 5 minute future bound stays.
- [Simultaneous taps] -> R9.

## Migration Plan

- Update the hub and spokes in any order. No config, state or inbox migration.
- Existing `limits.json` files are read as they are; the first write adds the per-window times.
- A figure already stored too low corrects itself at the next higher report.
- Rollback: check out the previous commit; no data change is needed.

## Open Questions

Each has a recommendation, and the specs assume it. Record each answer under its R entry as `Decided:`.

1. Should the rule live in both the tap (one host, so a stale session cannot overwrite `limits.json`) and the hub (across hosts)?
   Recommendation: both (R2). Either alone leaves one of the two overwrites in place.
2. Should each window be judged separately and carry its own `captured_at`, closing TODO follow-up 22?
   Recommendation: yes to both (R3, R4). One shared time would give a false age to a kept or carried window.
3. When unexpired captures disagree on `resets_at`, which reset time wins: the one from the newest capture, or the latest `resets_at`?
   Recommendation: the newest capture (R3). It follows an account switch at once; "latest wins" could pin another account's weekly figure for up to 7 days.
4. Should an unexpired window always beat an expired one, even when the expired one was captured later, in both tap and hub?
   Recommendation: yes. This changes the current scenario "Stale host's window expired": the bar is `unknown` only if no host of the account holds an unexpired window.
5. Must `resets_at` match exactly, or within a tolerance?
   Recommendation: exactly (R10). Add a tolerance only if real values are seen to differ.
6. When the highest figure is older than the newest capture, what should `as of` show?
   Recommendation: the age of the newest capture that reported the figure shown (R5), with no extra marker.
7. How should a real decrease inside one window (plan change, provider correction, account change that keeps the reset time) or a wrong high value clear?
   Recommendation: wait for the reset; document deleting `limits.json` (and a dead host's inbox file) as the manual way (R6). No time limit, no new command. The cost is up to 7 days of a too-high weekly bar.
8. What should happen when hosts on different accounts share one `account` label?
   Recommendation: nothing in code; document that a label means one account (R7).
9. Is an optional per-window `captured_at` with `schema` unchanged, and `limits.captured_at` redefined as the newest window time, acceptable for mixed versions?
   Recommendation: yes (R8). No minimum version and no upgrade order.
10. Is it acceptable that two taps running at the same instant can still lose the higher figure?
    Recommendation: yes, no lock (R9). It needs an exact overlap and mends at the next report of the higher figure.
