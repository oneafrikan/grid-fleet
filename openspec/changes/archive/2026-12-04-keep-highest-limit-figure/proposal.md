## Why

A stale limits figure can replace a newer, higher one for the same limit window, so the dashboard can show far less usage than the account really has.

Observed on 2026-12-04 (fact):
- Two hosts on one account captured the same weekly window (identical `resets_at`) 2 seconds apart: one with 13%, the other with 6%.
- The maintainer ran `/usage` on the host that reported 6%: the true figure was 13%, and the account was the same.
- grid-fleet stored the 6% with a fresh `captured_at`.
- The hub showed 13% only because the 13% capture was 2 seconds newer.

Unverified hypothesis: an idle Claude Code session redrew its status line (a settings change had just happened) and sent the figures from its last API response. The fix below does not depend on this being the cause.

The same overwrite exists on a single host: the tap replaces a stored window with whatever the latest payload holds, whichever session sent it.

## What Changes

Maintainer decisions (2026-12-04): among captures sharing a reset time, show the highest percentage; and every recommendation of the proposal review was accepted. See the `Decided:` entries in `design.md`.

- The tap keeps the stored percentage when a payload reports a lower one for the same window and `resets_at`.
- The tap does not let an already expired window replace a stored one that has not reset.
- The hub applies the same rule across the hosts of one account, instead of taking the greatest `captured_at`.
- Each window is judged separately and records its own `captured_at`; `as of <age>` becomes the age of the newest report of the figure shown.
- `limits.captured_at` stays, and becomes the newest of the window capture times.
- Windows with different `resets_at`: an unexpired one beats an expired one; among unexpired ones the newest capture picks the reset time.
- A wrong or outdated high figure clears when the window resets, or by deleting the files that hold it. No new command and no time limit.
- Snapshot `schema` stays 1: the per-window `captured_at` is an added key that older code ignores.

## Non-goals

- Detecting or filtering idle or stale Claude Code sessions.
- Detecting account labels shared by hosts on different accounts, or reading the account from Claude.
- Keeping limits history on the hub, or letting `view` or the receiving side write state.
- A time limit after which a lower figure takes over.
- A command to reset stored limits.
- Locking `limits.json` against taps that run at the same instant.
- Tolerance matching of `resets_at` values that are close but not equal.
- Any new warning, screen element or change to limit bar layout and colours.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `limits-capture`: the stored slice gains a per-window `captured_at`; a stale payload no longer replaces a higher or unexpired stored window; `collect` passes the per-window time on.
- `hub-view-tui`: selection of each window across the hosts of an account, and the meaning of `as of <age>`.

## Impact

- Code: `grid_fleet/limits.py` (merge rule, reader), `grid_fleet/hub.py` (window selection); tests. `grid_fleet/view.py` and `grid_fleet/snapshot.py` need no change.
- Data: `limits.json` and the snapshot `limits` section gain `captured_at` inside each window; both schemas stay 1.
- Behaviour: a legitimate drop inside one window is not shown until the window resets or the stored figure is deleted.
- Rollout: the cross-host fix needs the hub updated; the single-host fix needs each spoke updated. Any order is safe.
- Performance: the tap gains no import; its 50 ms bound still applies.
- Privacy: no new field is read from the payload; the added time comes from the host clock.
- Docs: `README.md` (limits strip, tap record contents, privacy, clearing a stored figure), `CLAUDE.md`.
- Ordering: see "Relation to other changes" in `design.md`.
- No new dependencies. Python 3.9 stdlib.
