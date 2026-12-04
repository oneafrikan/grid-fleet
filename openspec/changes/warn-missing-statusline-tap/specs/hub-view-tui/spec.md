## ADDED Requirements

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
