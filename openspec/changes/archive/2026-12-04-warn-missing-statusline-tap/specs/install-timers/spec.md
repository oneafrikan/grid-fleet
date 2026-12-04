## ADDED Requirements

### Requirement: statusLine tap record
grid-fleet SHALL keep a local record, mode 0600 in the state directory, of the settings files the tap is installed into. `install --statusline` SHALL add the settings file of the current Claude directory after a confirmed and successful change. It SHALL also add it when it finds that statusLine already wrapped: the tap wrapper is the command itself, or the command is counted as carrying the tap inline (see "Which statusLine commands are rewritten"). There is then no settings change to make (such a command MUST NOT be wrapped a second time), only grid-fleet's own record is written, and neither a prompt nor an interactive terminal is needed. A confirmed `--uninstall` or `--statusline --uninstall` SHALL remove the current Claude directory's settings file from the record, including when there is nothing to restore because the tap is no longer in `statusLine.command`. In that case the uninstall plan SHALL say that grid-fleet will stop watching the file, and the removal SHALL need the same interactive terminal and confirmation as any other uninstall step. This also applies to an earlier install that is recognised only from the config and not yet recorded. The record SHALL be left as it is when the user declines, when a step that needs confirmation (an install that changes statusLine, or any uninstall) has no interactive terminal, or when the restore is refused. A confirmed uninstall that restores the statusLine or stops watching a file SHALL leave a record file in place, creating it if there was none, empty when nothing else is recorded. Changing the record SHALL NOT by itself modify the config or any settings file. Counting a tap as inline never leads to a rewrite: restoring and uninstalling rewrite only a command that is the wrapper itself. A tap invocation inside a script that statusLine runs cannot be seen and is not counted. When an uninstall finds the tap only inline, it SHALL NOT report that statusLine is not wrapped; it SHALL print a fixed text saying that the tap call is inside another command, is still running and must be removed by hand, and that the watch resumes at the next collect if the file is the one collect itself uses. That text MUST NOT contain any part of the command. It is the same for every command counted as inline, but the watch resumes only where the presence check sees the invocation: for a command counted only by its second to fourth words, including one over the check's length bound, `collect` does not take the file up again.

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

### Requirement: Which statusLine commands are rewritten
Restoring and uninstalling SHALL rewrite a command only when the tap wrapper is the command itself: the whole command, leading and trailing spaces, tabs, carriage returns and newlines aside, is a single shell command whose second to fourth words are the grid-fleet script, `tap` and `--`, with no operator, redirect, parenthesis, backquote, newline, comment or line continuation outside quotes. Here, unlike in a shell, a carriage return separates words. The first word is not checked. A command of that shape whose words after `--` are neither empty nor `/bin/sh -c <original>` still counts as the wrapper: `install --statusline` leaves it unchanged as already wrapped, and its restore SHALL be refused with a non-zero exit, leaving the settings file and the record as they were.

Any other command SHALL be counted as carrying the tap inline when the presence check of `limits-capture` sees an invocation in it, or when all of these hold: it splits on white space into words with balanced quotes (comments read as ordinary text), its second to fourth words are those three, and no comment certainly hides that invocation. A comment certainly hides it when the first unquoted `#` that opens a word comes before the word `tap` and `tap --` follows on the line of that `#`. Only that first `#` is judged: when its line does not hold `tap --`, the invocation does not count as hidden even if a later comment hides it (for example the interpreter on one comment line and `#<script> tap --` on the next, with or without a `\` ending the first). For this, a word opens at the start of the command or after a space, tab, newline, `;`, `&` or `|`, a line continuation changes nothing, and judgement stops at an opening parenthesis or a backquote; an unmatched `)` does not stop it.

Every other command MAY be treated as having no tap, even where a shell would run one: the presence check cannot cut some commands (for example one with an apostrophe in a heredoc body), reads some differently from a shell (see `limits-capture`) and does not cut commands over its length bound. A command of at most that bound whose only tap call is in a comment that hides it as above SHALL NOT be counted as carrying a tap.

#### Scenario: Text attached to the wrapper is never restored over
- **WHEN** `install --statusline --uninstall` is confirmed for a recorded file whose command is the wrapper with something attached before or after it by an operator, redirect, comment or newline, such as `x;<wrapper>` or `<wrapper>>log`, and the presence check sees the invocation
- **THEN** the settings file and the config are byte-identical, it is reported as a tap inside another command and the record no longer lists the file

#### Scenario: Wrapper followed by text the presence check cannot cut
- **WHEN** the command starts with the wrapper, splits into words with balanced quotes and the presence check sees no invocation, for example `<wrapper> #'` followed by a line holding only `'`
- **THEN** `install --statusline` leaves it unchanged as already wrapped, and uninstall does not rewrite it and reports a tap inside another command

#### Scenario: Wrapper with an extra argument
- **WHEN** `install --statusline --uninstall` runs for a recorded file whose command is `<wrapper> extra`
- **THEN** the restore is refused, it exits non-zero and the settings file and the record are unchanged

#### Scenario: Commented-out wrapper
- **WHEN** the command is at most 64 KiB and its only tap call is a wrapper behind a `#` that hides it as above, such as `#<wrapper>`
- **THEN** uninstall does not rewrite it and reports that statusLine is not wrapped, and `install --statusline` offers to wrap it behind the usual diff and confirmation

#### Scenario: Shell syntax inside the saved original
- **WHEN** an uninstall is confirmed for a wrapper as grid-fleet writes it, whose quoted original holds `;`, `#`, quotes or newlines
- **THEN** the original is restored exactly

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
