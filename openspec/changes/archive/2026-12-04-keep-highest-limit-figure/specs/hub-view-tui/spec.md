## MODIFIED Requirements

### Requirement: Limits shown once per account
The view SHALL show the 5-hour and 7-day limit bars once per `account`. Hosts of any status that have a snapshot (fresh or stale) contribute: limits are a property of the account, not of the host, and the capture age plus the `resets_at` rule keep a stale host's capture honest. Hosts that never reported have no snapshot and contribute nothing.

Each window SHALL be chosen separately from the snapshots that hold a usable value for it. A window's capture time is its own `captured_at` when that is usable, otherwise the snapshot's `limits.captured_at`. If any candidate's `resets_at` is in the future, candidates whose `resets_at` has passed SHALL be ignored. The reset time in force is the `resets_at` of the remaining candidate with the greatest capture time. The bar SHALL show the highest used percentage among the remaining candidates with exactly that `resets_at`, annotated with the age of the greatest capture time among those reporting that percentage.

A window whose `resets_at` has passed MUST render as `unknown`. An absent window MUST render as `unknown`, not 0 percent. A snapshot whose `limits.captured_at` is more than 5 minutes ahead of the hub clock MUST be ignored for limits, and so MUST a window whose own `captured_at` is, so a future-dated capture cannot win permanently.

#### Scenario: Three hosts, one account
- **WHEN** three fresh hosts share account `default` and report different percentages for the same reset times
- **THEN** exactly one 5h bar and one 7d bar are shown, each with the highest percentage

#### Scenario: Newer capture is lower
- **WHEN** one host captured 13 percent and another captured 6 percent 2 seconds later for the same `seven_day` `resets_at`
- **THEN** the 7d bar shows 13 percent with the age of the 13 percent capture

#### Scenario: Same figure from several hosts
- **WHEN** two hosts report the highest percentage for the same reset time at different capture times
- **THEN** the age shown is that of the more recent one

#### Scenario: Different reset times
- **WHEN** two unexpired captures of a window have different `resets_at`
- **THEN** the bar shows the figure and reset time of the more recently captured one, even if its percentage is lower

#### Scenario: Newer expired capture
- **WHEN** the most recent capture of a window has a `resets_at` in the past and an older capture's `resets_at` is in the future
- **THEN** the older, unexpired figure is shown

#### Scenario: Windows judged separately
- **WHEN** one host holds the highest `five_hour` figure and another the highest `seven_day` figure
- **THEN** each bar shows its own highest figure with its own age

#### Scenario: Snapshot without window capture times
- **WHEN** a snapshot's windows carry no `captured_at`
- **THEN** its `limits.captured_at` is used for each window and the highest percentage rule still applies

#### Scenario: Future-dated window
- **WHEN** a window's own `captured_at` is more than 5 minutes ahead of the hub clock
- **THEN** that window is ignored

#### Scenario: Stale host holds the latest capture
- **WHEN** a stale host's capture is the latest for its `account` and no host reports a higher percentage for the same reset time
- **THEN** its percentages are shown for that account, annotated with the capture age (for example `as of 3d04h ago` for a capture over a day old), while its row in the hosts table stays grey `unknown` and its numbers stay out of the totals, leaderboard and sparkline

#### Scenario: Stale host holds an older, higher figure
- **WHEN** a stale host holds a higher percentage than a fresh host's more recent capture for the same reset time
- **THEN** the stale host's percentage is shown with its own capture age

#### Scenario: Stale-only account
- **WHEN** every host of an `account` is stale
- **THEN** that account still gets a limits block built from the stale hosts' captures

#### Scenario: Window expired
- **WHEN** every stored `five_hour.resets_at` of an account is in the past
- **THEN** the 5h bar renders `unknown`

#### Scenario: Stale host's window expired
- **WHEN** a stale host holds the only `five_hour` capture of an account and its `resets_at` is in the past
- **THEN** the 5h bar renders `unknown`

#### Scenario: No limits anywhere
- **WHEN** no snapshot has `limits`
- **THEN** the limits strip shows `unknown` for both windows

#### Scenario: Two accounts
- **WHEN** snapshots carry two distinct `account` labels
- **THEN** a limits block is shown for each, and no figure of one affects the other
