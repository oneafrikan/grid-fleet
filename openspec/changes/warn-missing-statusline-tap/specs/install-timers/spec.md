## ADDED Requirements

### Requirement: statusLine tap record
grid-fleet SHALL keep a local record, mode 0600 in the state directory, of the settings files the tap is installed into. `install --statusline` SHALL add the settings file of the current Claude directory after a confirmed and successful change, and also when it finds that statusLine already wrapped. A confirmed `--uninstall` or `--statusline --uninstall` SHALL remove the current Claude directory's settings file from the record, including when there is nothing to restore because the tap is no longer in `statusLine.command`. In that case the uninstall plan SHALL say that grid-fleet will stop watching the file, and the removal SHALL need the same interactive terminal and confirmation as any other uninstall step. This also applies to an earlier install that is recognised only from the config and not yet recorded. The record SHALL be left as it is when the user declines, when there is no terminal, or when the restore is refused. A confirmed uninstall that restores the statusLine or stops watching a file SHALL leave a record file in place, creating it if there was none, empty when nothing else is recorded. Changing the record SHALL NOT by itself modify the config or any settings file.

#### Scenario: Install records
- **WHEN** `install --statusline` is confirmed
- **THEN** the record lists that settings file

#### Scenario: Declined install
- **WHEN** the user declines `install --statusline`
- **THEN** the record is unchanged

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
