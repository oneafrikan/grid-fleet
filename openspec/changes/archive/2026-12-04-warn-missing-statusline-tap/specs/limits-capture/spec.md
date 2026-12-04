## ADDED Requirements

### Requirement: Missing tap detection
`grid-fleet collect` SHALL check every settings file in the tap record, at the recorded location, whatever Claude directory its own environment points at. The tap is present when `statusLine.command` invokes `grid-fleet tap --`, either as the command itself or written inline inside a larger command string, including inside a quoted argument to a shell or another wrapper. Spaces, tabs and carriage returns SHALL separate words, and shell operators, redirects, parentheses, backquotes and newlines SHALL separate them even without surrounding white space. Text after an unquoted `#` at the start of a word, as so cut, SHALL be ignored as a comment to the end of its line, at every level of quoting; a `#` inside such a word SHALL NOT start one. This differs from a shell in known ways: to a shell a carriage return does not separate words, a comment inside backquotes ends at the closing backquote, and a `#` directly after the `)` that closes a substitution is part of a word. In those cases an invocation that a shell would run can be read as commented out. A command that cannot be cut into words, for example one left with an unterminated quote by an apostrophe in a heredoc body, counts as having no invocation. The check is textual and executes nothing, so an invocation that is only mentioned (for example after `echo` or `||`, or in a quoted message) still counts as present. The tap is missing when the file does not exist, has no `statusLine`, has no command string, or has a command with no such invocation. When the tap is missing from at least one recorded file, the snapshot `warnings` SHALL contain the exact string `statusLine tap missing` once. A recorded file that exists but cannot be read or parsed as a JSON object SHALL NOT count as missing; `warnings` SHALL instead contain the exact string `statusLine tap check failed` once. Neither case SHALL fail the run. With an empty record, `collect` SHALL add neither warning. The check SHALL be bounded: a path that is not a regular file, a settings file larger than 1 MiB, and a command longer than 64 KiB that mentions `grid-fleet` SHALL count as ones that cannot be read.

#### Scenario: Oversized or non-regular file
- **WHEN** a recorded path is a FIFO, a directory or a device, or the settings file or its command is over the bound, and collect runs
- **THEN** `warnings` contains `statusLine tap check failed` and collect exits 0 without blocking

#### Scenario: Replaced by another command
- **WHEN** a recorded settings file's `statusLine.command` has been replaced by a command with no `grid-fleet tap --` invocation and collect runs
- **THEN** `warnings` contains `statusLine tap missing` and collect exits 0

#### Scenario: statusLine removed
- **WHEN** a recorded settings file has no `statusLine`, or the file no longer exists
- **THEN** `warnings` contains `statusLine tap missing`

#### Scenario: Tap intact
- **WHEN** a recorded settings file holds the wrapper `install --statusline` wrote
- **THEN** `warnings` contains neither tap warning

#### Scenario: Inline chaining
- **WHEN** another tool's `statusLine.command` carries the whole tap invocation inside a quoted argument
- **THEN** `warnings` contains neither tap warning

#### Scenario: Operator joined to the invocation
- **WHEN** the recorded command has an operator or redirect directly against the invocation, for example `; true` after the installed wrapper or `x;` before it
- **THEN** `warnings` contains neither tap warning

#### Scenario: Commented out
- **WHEN** the only `grid-fleet tap --` in a recorded command follows an unquoted `#` that starts a word
- **THEN** `warnings` contains `statusLine tap missing`

#### Scenario: Indirect chaining
- **WHEN** a recorded file's `statusLine.command` runs a wrapper script that calls the tap, and the command string itself has no `grid-fleet tap --` invocation
- **THEN** `warnings` contains `statusLine tap missing`, because the script is not followed

#### Scenario: Never installed
- **WHEN** nothing is recorded, there is no evidence of an earlier install and the settings file has some other statusLine or none
- **THEN** `warnings` contains neither tap warning

#### Scenario: Settings unreadable
- **WHEN** a recorded settings file holds invalid JSON
- **THEN** `warnings` contains `statusLine tap check failed`, not `statusLine tap missing`, and collect exits 0

#### Scenario: Several Claude directories
- **WHEN** two settings files are recorded and the tap is missing from one of them
- **THEN** `warnings` contains `statusLine tap missing` exactly once

#### Scenario: Timer environment
- **WHEN** the tap was installed into a non-default Claude directory and collect runs without the environment variable that selected it
- **THEN** the recorded file is still the one checked

### Requirement: Detection is read-only and private
Detection MUST NOT write, create, rename or back up any settings file. It SHALL use only `statusLine` from the parsed file and MUST NOT store, print, log or send any other part of it. The tap warnings SHALL be fixed strings: snapshots, logs and warnings MUST NOT carry the `statusLine` command text, any part of it, any file path or any error text from reading the file. The tap record is local state and MUST NOT appear in a snapshot.

#### Scenario: Settings untouched
- **WHEN** collect runs with a recorded settings file in any condition
- **THEN** the file is byte-identical, its mtime is unchanged and no file is added beside it

#### Scenario: Nothing from the command leaves the machine
- **WHEN** the replacing command and the settings file contain distinctive strings and paths and collect runs
- **THEN** none of those strings appears in the snapshot, the summary line or stderr

### Requirement: Earlier installs are recognised
`collect` SHALL add the settings file of its own Claude directory to the tap record when it finds the tap present there. When no tap record file exists at all and the grid-fleet config holds a non-empty string in `statusline_original`, `collect` SHALL treat that settings file as previously installed and record it. Once a record file exists, including an empty or unusable one, `collect` MUST NOT infer an install from the config. This holds also when `install` or an uninstall created the record before the first collect, so Claude directories not yet recorded are then not inferred (accepted limitation). A captured limits file alone MUST NOT be treated as evidence of an install. Failure to write the record SHALL NOT fail the run.

#### Scenario: Intact tap adopted
- **WHEN** a tap installed before this change is still in the settings file and collect runs, and the tap is later replaced
- **THEN** the later run warns `statusLine tap missing`

#### Scenario: Already lost before upgrade
- **WHEN** no record file exists, `statusline_original` is a non-empty string and the settings file has no tap
- **THEN** the first collect warns `statusLine tap missing`

#### Scenario: Forgotten stays forgotten
- **WHEN** the record file exists and is empty while `statusline_original` is still a non-empty string
- **THEN** collect adds no tap warning

#### Scenario: Install before the first collect
- **WHEN** no record file exists, `statusline_original` is a non-empty string, `install --statusline` records one Claude directory and collect then runs for another directory with no tap
- **THEN** collect does not record the other directory

#### Scenario: Leftover capture
- **WHEN** a limits file exists, no record file exists and `statusline_original` is null or absent
- **THEN** collect adds no tap warning
