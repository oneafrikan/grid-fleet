## ADDED Requirements

### Requirement: Output token chart
Where the view draws the output-token chart beside the subagent leaderboard, the chart SHALL show output tokens per UTC date over at most 7 days, summed across fresh hosts, oldest first, and SHALL state the largest value in words as `max <value>`. The chart SHALL NOT make the panel taller than the leaderboard beside it requires, and SHALL NOT change the hosts table, the limits strip or the leaderboard.

When the panel has three or more content rows, the chart SHALL use all of them: one column per day, bars rising from a common baseline above a row of day-of-month labels, with the largest day filling every bar row. `max <value>` SHALL follow the chart title when the title line over the chart has room for both, and otherwise SHALL take the first content row. When the panel has two content rows, the chart SHALL be one row of bars with `max <value>` and one row giving the first and last date.

A day with zero tokens SHALL be drawn differently from a day with any tokens, and a larger value SHALL NOT be drawn lower than a smaller one. The figure in `max <value>` SHALL NOT be cut short. With no per-day data the chart SHALL say `no data` rather than draw zeros. In ASCII mode the chart SHALL use ASCII characters only, and without colour it SHALL carry the same information. No line SHALL exceed the terminal width at any size from 60x16 up.

#### Scenario: Chart fills the panel
- **WHEN** the leaderboard beside the chart has six rows and there is room for them
- **THEN** the chart occupies all six content rows, with the largest day filling every bar row and a day-of-month label under each column

#### Scenario: Peak beside the title
- **WHEN** the title line over the chart has room for the title and `max 3M`
- **THEN** `max 3M` follows the title

#### Scenario: Peak on its own row
- **WHEN** the terminal is 80 columns wide and the panel has three or more content rows
- **THEN** `max <value>` is the chart's first content row, in full

#### Scenario: Two content rows
- **WHEN** the panel has only two content rows
- **THEN** the chart is one row of bars with `max <value>` and one row with the first and last date

#### Scenario: Narrow terminal
- **WHEN** the terminal is too narrow to draw the chart beside the leaderboard
- **THEN** no chart is drawn and the leaderboard takes the full width

#### Scenario: Zero and tiny days
- **WHEN** one day has zero tokens, another has 1 token and the largest has far more
- **THEN** the zero day and the 1-token day are drawn differently

#### Scenario: All zero
- **WHEN** every reported day has zero tokens
- **THEN** each day is drawn as zero on the baseline and the chart states `max 0`

#### Scenario: Fewer than seven days
- **WHEN** only two days are reported
- **THEN** two columns are drawn with their two day labels

#### Scenario: No per-day data
- **WHEN** no fresh host reports per-day tokens
- **THEN** the chart column says `no data` and states no maximum

#### Scenario: ASCII and no colour
- **WHEN** ASCII mode is on or `NO_COLOR` is set
- **THEN** the chart is readable and `max <value>` is present as text
