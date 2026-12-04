## MODIFIED Requirements

### Requirement: Slice-only atomic capture
When the payload contains `rate_limits`, the tap SHALL write only `captured_at` and, per window, `used_pct`, `resets_at` and that window's own `captured_at` to the limits file, with mode 0600, by writing a temporary file and renaming it. Every `captured_at` comes from the host clock. The file-level `captured_at` SHALL equal the greatest window `captured_at` in the file. The tap MUST NOT store any other payload field.

#### Scenario: Both windows present
- **WHEN** the payload has `five_hour` and `seven_day` and no limits file exists
- **THEN** the file contains both windows, each with `captured_at` equal to the file-level `captured_at`, and nothing else from the payload

#### Scenario: One window absent
- **WHEN** the payload has only `five_hour`
- **THEN** the file's `seven_day` keeps its previous value and its own `captured_at` only if that value's `resets_at` is still in the future, otherwise it is omitted

#### Scenario: Concurrent sessions
- **WHEN** several sessions invoke the tap at the same moment
- **THEN** the file is always complete valid JSON

## ADDED Requirements

### Requirement: Stale payloads do not replace stored figures
The tap SHALL judge each window separately against the stored window, treating a payload or stored window whose `used_pct` is outside 0-1000 as unusable. When the payload's `used_pct` is lower than the stored one and both have the same `resets_at`, the tap SHALL keep the stored `used_pct` and its `captured_at`. When the payload's window has a `resets_at` that is not in the future and the stored window's `resets_at` is, the tap SHALL keep the stored window and its `captured_at`. In every other case in which the payload holds the window, including an equal `used_pct`, the payload's figure SHALL be stored with `captured_at` set to now. A stored window without a usable `captured_at` SHALL take the file-level one, and a stored `captured_at` later than now SHALL be treated as now. These rules apply to invocations that do not overlap; when invocations overlap, the last writer MAY win.

#### Scenario: Lower figure for the same reset time
- **WHEN** the file holds `seven_day` at 13 captured earlier and a payload reports 6 with the same `resets_at`
- **THEN** the file still holds 13 with the earlier `captured_at`

#### Scenario: Higher or equal figure
- **WHEN** a payload reports a `used_pct` equal to or above the stored one with the same `resets_at`
- **THEN** the file holds the payload's figure with `captured_at` set to now

#### Scenario: Windows judged separately
- **WHEN** one payload reports a lower `five_hour` and a higher `seven_day` than stored, with unchanged reset times
- **THEN** `five_hour` keeps its figure and time, `seven_day` takes the new figure and time, and the file-level `captured_at` is now

#### Scenario: New window
- **WHEN** a payload reports a lower figure with a different `resets_at` that is in the future
- **THEN** the payload's figure and `resets_at` are stored

#### Scenario: Expired payload window
- **WHEN** the stored window has not reset and a payload reports a window whose `resets_at` has passed
- **THEN** the stored window is kept

#### Scenario: File from an earlier version
- **WHEN** the stored file has no per-window `captured_at` and a payload reports a lower figure for the same `resets_at`
- **THEN** the stored figure is kept and is written with the earlier file-level `captured_at`

#### Scenario: Clock stepped back
- **WHEN** a kept window's stored `captured_at` is later than now
- **THEN** it is written as now

### Requirement: Window capture time reaches the snapshot
`grid-fleet collect` SHALL copy a window's `captured_at` from the limits file into the snapshot's `limits` window when it is a finite number, and SHALL otherwise omit it without dropping the window. The snapshot `schema` and the limits file `schema` SHALL stay 1.

#### Scenario: Passed through
- **WHEN** the limits file holds windows with their own `captured_at`
- **THEN** the snapshot's windows carry the same values

#### Scenario: Older limits file
- **WHEN** the limits file has no per-window `captured_at`
- **THEN** the snapshot carries the windows without it and `limits.captured_at` unchanged
