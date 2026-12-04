## ADDED Requirements

### Requirement: statusLine tap record
grid-fleet SHALL keep a local record, mode 0600 in the state directory, of the settings files the tap is installed into. `install --statusline` SHALL add the settings file of the current Claude directory after a confirmed and successful change. It SHALL also add it when it finds that statusLine already wrapped: the tap wrapper is the command itself, or the command carries a tap invocation inline that the presence check of `limits-capture` can see. There is then no settings change to make (an inline tap MUST NOT be wrapped a second time), only grid-fleet's own record is written, and neither a prompt nor an interactive terminal is needed. A confirmed `--uninstall` or `--statusline --uninstall` SHALL remove the current Claude directory's settings file from the record, including when there is nothing to restore because the tap is no longer in `statusLine.command`. In that case the uninstall plan SHALL say that grid-fleet will stop watching the file, and the removal SHALL need the same interactive terminal and confirmation as any other uninstall step. This also applies to an earlier install that is recognised only from the config and not yet recorded. The record SHALL be left as it is when the user declines, when a step that needs confirmation (an install that changes statusLine, or any uninstall) has no interactive terminal, or when the restore is refused. A confirmed uninstall that restores the statusLine or stops watching a file SHALL leave a record file in place, creating it if there was none, empty when nothing else is recorded. Changing the record SHALL NOT by itself modify the config or any settings file. Counting an inline tap as already wrapped applies to that no-change decision of `install --statusline` only: restoring and uninstalling SHALL go on rewriting a command only when the tap wrapper is the command itself. That is the case only when the whole command, surrounding white space aside, is a single shell command whose second to fourth words are the grid-fleet script, `tap` and `--`, with no operator, redirect, parenthesis, backquote, newline, comment or line continuation outside quotes. A command with anything else around its tap call SHALL be handled as carrying the tap inline, and a tap call that is only in a comment does not count at all. A command too long for the presence check whose second to fourth words are those SHALL still be counted as carrying the tap, so that it is not wrapped a second time. A tap invocation inside a script that statusLine runs cannot be seen and is not counted. When an uninstall finds the tap only inline, it SHALL NOT report that statusLine is not wrapped; it SHALL print a fixed text saying that the tap call is inside another command, is still running and must be removed by hand, and that the watch resumes at the next collect if the file is the one collect itself uses. That text MUST NOT contain any part of the command.

#### Scenario: Install records
- **WHEN** `install --statusline` is confirmed
- **THEN** the record lists that settings file

#### Scenario: Declined install
- **WHEN** the user declines `install --statusline`
- **THEN** the record is unchanged

#### Scenario: Already wrapped without a terminal
- **WHEN** `install --statusline` runs with no interactive terminal, statusLine is already wrapped and the settings file is not recorded
- **THEN** it exits 0 without prompting, the record lists that settings file, the settings file and the config are byte-identical and no backup is made

#### Scenario: Inline tap is not wrapped again
- **WHEN** `install --statusline` runs where the statusLine command carries the tap invocation inline, for example inside a quoted argument of another tool
- **THEN** it exits 0 without prompting, the record lists that settings file, the settings file and the config are byte-identical and no backup is made

#### Scenario: Inline tap is never restored over
- **WHEN** `install --statusline --uninstall` is confirmed for a recorded file whose command carries the tap only inline
- **THEN** the settings file and the config are byte-identical and the record no longer lists the file

#### Scenario: Text attached to the wrapper is never restored over
- **WHEN** `install --statusline --uninstall` is confirmed for a recorded file whose command is the wrapper with something attached before or after it, such as `x;<wrapper>` or `<wrapper>>log`
- **THEN** the settings file and the config are byte-identical, it is reported as a tap inside another command and the record no longer lists the file

#### Scenario: Commented-out wrapper
- **WHEN** the only tap call in the statusLine command is in a comment, such as `#<wrapper>`
- **THEN** uninstall does not rewrite it and reports that statusLine is not wrapped, and `install --statusline` offers to wrap it behind the usual diff and confirmation

#### Scenario: Shell syntax inside the saved original
- **WHEN** an uninstall is confirmed for a wrapper as grid-fleet writes it, whose quoted original holds `;`, `#`, quotes or newlines
- **THEN** the original is restored exactly

#### Scenario: Uninstall names an inline tap
- **WHEN** an uninstall runs where the statusLine command carries the tap only inline, whether or not anything is then confirmed
- **THEN** the plan says the tap call is inside another command, is still running and must be removed by hand, and that the watch resumes at the next collect if the file is collect's own, and none of the command is printed in that text

#### Scenario: Tap inside a script is not seen
- **WHEN** statusLine runs a script that calls the tap and `install --statusline` runs
- **THEN** it treats statusLine as not wrapped and changes nothing without the usual confirmation

#### Scenario: Change needed without a terminal
- **WHEN** `install --statusline` runs with no interactive terminal and statusLine is not wrapped
- **THEN** it exits non-zero and the record is unchanged

#### Scenario: Intentional uninstall is silent
- **WHEN** `install --statusline --uninstall` restores the original statusLine and collect then runs
- **THEN** the settings file is not in the record and no tap warning is added

#### Scenario: Stop watching a lost tap
- **WHEN** another command has replaced the tap and `install --statusline --uninstall` is confirmed
- **THEN** the settings file and the config are byte-identical, the record no longer lists the file and later collects add no tap warning

#### Scenario: Declined uninstall
- **WHEN** the user declines that confirmation
- **THEN** the record is unchanged and collect still warns

#### Scenario: Never installed
- **WHEN** `install --statusline --uninstall` runs where nothing is recorded or recognised and the statusLine is not wrapped
- **THEN** it reports nothing to remove and writes nothing

### Requirement: Record write failure is reported
When `install --statusline`, `--uninstall` or `--statusline --uninstall` needs to write the tap record and cannot, it SHALL print a fixed error that carries no error text and no path beyond what install already prints, exit non-zero, and leave in place any settings change it has already made. This includes the already-wrapped case with no interactive terminal. A record that already holds what is needed requires no write and is not a failure.

#### Scenario: Unwritable after an install
- **WHEN** a confirmed `install --statusline` has changed the settings file and the record cannot be written
- **THEN** it exits non-zero with the fixed error and the settings file keeps the tap

#### Scenario: Unwritable when already wrapped without a terminal
- **WHEN** `install --statusline` runs with no interactive terminal, statusLine is already wrapped and the record cannot be written
- **THEN** it exits non-zero with the fixed error and the settings file and config are byte-identical

#### Scenario: Unwritable after a restore
- **WHEN** a confirmed uninstall has restored the statusLine and the record cannot be written
- **THEN** it exits non-zero with the fixed error and the statusLine stays restored

#### Scenario: Unwritable when stopping a watch
- **WHEN** a confirmed uninstall has nothing to restore and cannot remove the file from the record
- **THEN** it exits non-zero with the fixed error and the settings file and config are byte-identical
