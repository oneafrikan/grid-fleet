# hub-view-tui Specification

## Purpose
Show the whole fleet at a glance in a btop-style terminal dashboard on the hub, honest about stale data.

## Requirements

### Requirement: Read snapshots directly
`grid-fleet view` SHALL read `<host>.json` files from the local inbox and SHALL NOT open any network port or contact other machines.

#### Scenario: No network use
- **WHEN** view runs
- **THEN** it creates no listening socket and no outbound connection

#### Scenario: Auto refresh
- **WHEN** a new `<host>.json` lands in the inbox while view is running
- **THEN** the display reflects it within `refresh_s` seconds plus one redraw

### Requirement: Per-host sessions and tokens
The view SHALL show for each host the busy, waiting and idle session counts (idle is shown in a muted style, never in the busy or waiting colour) and output tokens for 24 hours and 7 days as the headline, with input plus cache tokens on a separate muted line, and a total row. Token figures use k / M / G with at most one decimal, and a trailing `.0` is dropped (so 400000 renders `400k` and 3100000 renders `3.1M`).

#### Scenario: Fresh host
- **WHEN** a host snapshot is fresh with 2 busy and 1 waiting sessions
- **THEN** the host row shows busy 2 and waiting 1

#### Scenario: Idle sessions are visible
- **WHEN** a host snapshot is fresh with 0 busy, 0 waiting and 1 idle session
- **THEN** the host row shows busy 0, waiting 0 and idle 1, so it does not look like a host with no session
- **AND** the total row sums idle across fresh hosts (for example `3` for hosts with 1 and 2 idle)
- **AND** where the terminal is too narrow for the idle column (the 60-column minimum), the column MAY be dropped, and the other columns are unchanged

#### Scenario: Output is the headline
- **WHEN** a snapshot has 400 thousand output tokens and 50 million cache-read tokens
- **THEN** the primary figure shown is 400k and the cache figure appears only on the muted secondary line

#### Scenario: Null section
- **WHEN** a host's `sessions` is `null`
- **THEN** its session cells (busy, waiting and idle) show `unknown`, not 0

#### Scenario: Partial totals
- **WHEN** a fresh host's `sessions` or `tokens` is `null`
- **THEN** the total sums the known values and appends `+` (for example `2+`), and is `unknown` if no fresh host reported that figure

### Requirement: Staleness
A host is stale when the age of its inbox file, measured on the hub clock, exceeds twice the snapshot `interval_s`, where an `interval_s` above 3600 is treated as 3600 (the installer only allows 300, 600 or 900). Stale hosts SHALL render as grey `unknown` with their age, and SHALL be excluded from totals, with the footer stating how many hosts are fresh.

#### Scenario: Stale host
- **WHEN** a host's inbox file is 41 minutes old and its `interval_s` is 600
- **THEN** its row shows grey `unknown` and `stale 41m`, and its numbers are not in the total

#### Scenario: Never reported
- **WHEN** `expected_hosts` names a host with no inbox file
- **THEN** it renders `unknown (never reported)`

#### Scenario: Clock skew
- **WHEN** a spoke's clock is wrong by one hour
- **THEN** staleness is unaffected because it uses the hub's file mtime

### Requirement: Subagent leaderboard
The view SHALL show the top 8 agent types by invocations over 7 days, summed across fresh hosts, with `main` included.

#### Scenario: Cross-host sum
- **WHEN** two fresh hosts each report `core-researcher` with 5 invocations
- **THEN** the leaderboard shows 10

### Requirement: Limits shown once per account
The view SHALL show the 5-hour and 7-day limit bars once per `account`, taken per window from the snapshot with the greatest `limits.captured_at`, annotated with the capture age. Hosts of any status that have a snapshot (fresh or stale) contribute: limits are a property of the account, not of the host, and the capture age plus the `resets_at` rule keep a stale host's capture honest. Hosts that never reported have no snapshot and contribute nothing. A window whose `resets_at` has passed MUST render as `unknown`. An absent window MUST render as `unknown`, not 0 percent. A snapshot whose `limits.captured_at` is more than 5 minutes ahead of the hub clock MUST be ignored for limits, so a future-dated capture cannot win permanently.

#### Scenario: Three hosts, one account
- **WHEN** three fresh hosts share account `default` and report different `captured_at`
- **THEN** exactly one 5h bar and one 7d bar are shown, from the latest capture

#### Scenario: Stale host holds the latest capture
- **WHEN** a stale host's `limits.captured_at` is the greatest for its `account`
- **THEN** its percentages are shown for that account, annotated with the capture age (for example `as of 3d04h ago` for a capture over a day old), while its row in the hosts table stays grey `unknown` and its numbers stay out of the totals, leaderboard and sparkline

#### Scenario: Stale-only account
- **WHEN** every host of an `account` is stale
- **THEN** that account still gets a limits block built from the stale hosts' captures

#### Scenario: Window expired
- **WHEN** the stored `five_hour.resets_at` is in the past
- **THEN** the 5h bar renders `unknown`

#### Scenario: Stale host's window expired
- **WHEN** a stale host holds the greatest capture but its `five_hour.resets_at` is in the past
- **THEN** the 5h bar renders `unknown`

#### Scenario: No limits anywhere
- **WHEN** no snapshot has `limits`
- **THEN** the limits strip shows `unknown` for both windows

#### Scenario: Two accounts
- **WHEN** snapshots carry two distinct `account` labels
- **THEN** a limits block is shown for each

### Requirement: Bad input tolerated
The view SHALL ignore dotfiles, files larger than 256 KiB, invalid JSON and snapshots with an unknown `schema`, and SHALL report the number skipped in the footer. It SHALL read at most 512 inbox files per scan, in name order, and count the rest as skipped.

#### Scenario: Corrupt file
- **WHEN** the inbox holds one valid and one corrupt file
- **THEN** the valid host renders and the footer shows `1 file skipped`

### Requirement: Terminal behaviour
The view SHALL redraw on terminal resize, show a one-line message below 60 columns by 16 rows, honour `NO_COLOR`, fall back to ASCII glyphs when the locale is not UTF-8 or `view.ascii` is true, quit on `q` or Ctrl-C leaving the terminal restored, and refresh immediately on `r`.

#### Scenario: Too small
- **WHEN** the terminal is 50 columns wide
- **THEN** a "terminal too small" message is shown instead of a broken layout

#### Scenario: Exit restores terminal
- **WHEN** the user presses `q`
- **THEN** the terminal is returned to its normal mode with the cursor visible

#### Scenario: No colour
- **WHEN** `NO_COLOR` is set
- **THEN** no colour attributes are used and meaning is still conveyed by text

### Requirement: Read-only
The view SHALL NOT write any file.

#### Scenario: Inbox untouched
- **WHEN** view runs for a minute and exits
- **THEN** inbox files are byte-identical and mtimes unchanged, and no file is created in the state dir

### Requirement: Missing tap is shown
For a fresh host whose snapshot `warnings` contains exactly `statusLine tap missing`, the view SHALL show the line `statusLine tap missing` under that host's row, in the warning colour, with the meaning carried by the text. The view SHALL print its own fixed text and MUST NOT display any other warning string from a snapshot. Stale and never-reported hosts SHALL NOT show the line. A `warnings` value that is absent or not a list SHALL be treated as no warning. The line SHALL fit at the 60-column minimum and counts against the rows available to the hosts table like any other host line. When the hosts table would otherwise be truncated, an affected host SHALL drop its muted in+cache line and keep its figures row and the warning line, so that at every size from 60x16 up at least one host is shown and the subagent panel is not drawn under a truncated table.

#### Scenario: Affected host
- **WHEN** a fresh host's snapshot carries the warning
- **THEN** `statusLine tap missing` appears under its row and under no other host

#### Scenario: Short of rows
- **WHEN** the terminal is 60x16 and two fresh hosts on two accounts with limits both carry the warning
- **THEN** at least one host is shown with its warning line, the rest are counted in the "more hosts not shown" notice and no subagent panel is drawn

#### Scenario: Limits still fed by another host
- **WHEN** one host of an account carries the warning and another supplies a recent capture for the same account
- **THEN** the limits strip shows the capture and the affected host still shows the line

#### Scenario: Stale host
- **WHEN** a stale host's snapshot carries the warning
- **THEN** its row shows only grey `unknown` and its age

#### Scenario: Other warnings stay hidden
- **WHEN** a snapshot carries other or hostile warning strings, or `warnings` is not a list
- **THEN** none of that text reaches the screen and the view does not fail

#### Scenario: No colour
- **WHEN** `NO_COLOR` is set
- **THEN** the line is still shown as text
