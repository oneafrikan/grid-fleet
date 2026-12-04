## ADDED Requirements

### Requirement: statusLine tap record
grid-fleet SHALL keep a local record, mode 0600 in the state directory, of the settings files the tap is installed into. `install --statusline` SHALL add the settings file of the current Claude directory after a confirmed and successful change. It SHALL also add it when it finds that statusLine already wrapped (the tap wrapper is the command itself): there is then no settings change to make, only grid-fleet's own record is written, and neither a prompt nor an interactive terminal is needed. A confirmed `--uninstall` or `--statusline --uninstall` SHALL remove the current Claude directory's settings file from the record, including when there is nothing to restore because the tap is no longer in `statusLine.command`. In that case the uninstall plan SHALL say that grid-fleet will stop watching the file, and the removal SHALL need the same interactive terminal and confirmation as any other uninstall step. This also applies to an earlier install that is recognised only from the config and not yet recorded. The record SHALL be left as it is when the user declines, when a step that needs confirmation (an install that changes statusLine, or any uninstall) has no interactive terminal, or when the restore is refused. A confirmed uninstall that restores the statusLine or stops watching a file SHALL leave a record file in place, creating it if there was none, empty when nothing else is recorded. Changing the record SHALL NOT by itself modify the config or any settings file.

#### Scenario: Install records
- **WHEN** `install --statusline` is confirmed
- **THEN** the record lists that settings file

#### Scenario: Declined install
- **WHEN** the user declines `install --statusline`
- **THEN** the record is unchanged

#### Scenario: Already wrapped without a terminal
- **WHEN** `install --statusline` runs with no interactive terminal, statusLine is already wrapped and the settings file is not recorded
- **THEN** it exits 0 without prompting, the record lists that settings file, the settings file and the config are byte-identical and no backup is made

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
