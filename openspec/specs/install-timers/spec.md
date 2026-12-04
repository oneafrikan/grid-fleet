# install-timers Specification

## Purpose
Set up the periodic collector and the optional statusLine tap safely: show first, change only on confirmation, undo cleanly.

## Requirements

### Requirement: Plan before apply
`grid-fleet install` SHALL by default only print what it would write and run, and SHALL change the system only when invoked with `--apply` and after an interactive confirmation.

#### Scenario: Default run
- **WHEN** `install` runs without `--apply`
- **THEN** it prints the planned files and commands and modifies nothing

#### Scenario: Non-interactive apply
- **WHEN** `install --apply` runs with no TTY for confirmation
- **THEN** it prints the plan, exits non-zero and modifies nothing

### Requirement: Platform timers
On macOS, install SHALL create a launchd user agent; on Linux, a systemd user service and timer. Both SHALL run `collect` then `push` every `interval_s`, where `interval_s` is 300, 600 or 900 and other values are rejected. No step requires root.

#### Scenario: macOS
- **WHEN** `install --apply` is confirmed on macOS with interval 600
- **THEN** a user LaunchAgent plist with a 600 second interval exists and is loaded

#### Scenario: Linux
- **WHEN** `install --apply` is confirmed on Linux
- **THEN** a user `.service` and `.timer` exist under the user systemd directory and the timer is enabled

#### Scenario: Invalid interval
- **WHEN** the interval is 120
- **THEN** install exits non-zero naming the allowed values

#### Scenario: Headless Linux
- **WHEN** the platform is Linux
- **THEN** install prints a note that `loginctl enable-linger` is needed for the timer to run while logged out, and does not run it

### Requirement: Config written by install
`install` SHALL accept `--hub ALIAS|local`, `--account LABEL` and `--interval 300|600|900`, and `install --apply` SHALL write `interval_s`, `hub` and `account` into the grid-fleet config so the timer interval and the staleness interval cannot disagree. A flag SHALL win over the stored value; an omitted flag SHALL keep the stored value, else the default (`interval_s` 600, `account` `"default"`). `--hub` SHALL be checked with the same validator `push` uses (the reserved value `local` is accepted) and `--account` SHALL be a non-empty printable-ASCII label of at most 32 characters without leading or trailing whitespace. The plan SHALL show the before and after of just these three keys and change nothing. The write SHALL be atomic (temp file then rename), SHALL preserve every other key, unknown keys and key order, and the file layout when it is one `json.dumps` can reproduce byte-for-byte (otherwise the file is normalised to 2-space JSON and the plan shows a note about it before the confirmation), SHALL create a missing file as mode 0600 with `schema`, `host_name` (derived as `collect` derives it) and the three keys and a missing config directory as mode 0700, and SHALL never change the mode of an existing directory. The config SHALL be written before the timer is loaded, so the first tick sees the right hub. `--statusline` and `--uninstall` SHALL NOT write these keys and SHALL reject `--hub` and `--account`.

#### Scenario: Config created
- **WHEN** `install --apply --hub H --interval 300 --account A` is confirmed and no config file exists
- **THEN** the config file exists with mode 0600 holding `schema`, `host_name`, `interval_s` 300, `hub` `"H"` and `account` `"A"`, and it was written before the timer was loaded

#### Scenario: Config updated
- **WHEN** `install --apply --hub H2` is confirmed and the config holds other keys, unknown keys and a different `hub`
- **THEN** only the `hub` value changes and every other key, unknown key and the key order is preserved

#### Scenario: Plan shows the change
- **WHEN** `install` runs without `--apply`
- **THEN** it prints each of the three keys as old value to new value (or "unchanged") and writes nothing, not even the config directory

#### Scenario: Unusable config left alone
- **WHEN** the existing config is not valid JSON, not an object, or has an unknown `schema`
- **THEN** install exits non-zero naming the file and the file is byte-identical afterwards

#### Scenario: Hostile values
- **WHEN** `--hub` fails the push validator (for example it starts with `-` or contains whitespace or shell metacharacters) or `--account` is not a valid label
- **THEN** install exits non-zero (usage error) and writes nothing

#### Scenario: Interval written
- **WHEN** `install --apply --interval 900` is confirmed while the config holds `interval_s` 600
- **THEN** the config holds `interval_s` 900, the timer interval is 900 and no interval-mismatch warning is printed

### Requirement: Hub required to apply
`install --apply` SHALL refuse when no `hub` is known, meaning neither `--hub` nor a stored `hub` in the config (or a stored `hub` the push validator rejects), because every `push` tick would fail. The refusal SHALL print the plan with a warning, exit non-zero with a message naming `--hub` and the config key `hub`, and write and run nothing; it SHALL come before the interactive-terminal check.

#### Scenario: No hub
- **WHEN** `install --apply` runs with no `--hub` and no `hub` in the config
- **THEN** it exits non-zero with a message naming `--hub` and `hub`, no file is written and the scheduler is not called

#### Scenario: Hub from config
- **WHEN** `install --apply` runs without `--hub` and the config already holds a usable `hub`
- **THEN** the apply proceeds and keeps that `hub`

#### Scenario: Apply twice
- **WHEN** `install --apply` is run twice with the same inputs
- **THEN** the second run reports nothing to change, including the config, and does not prompt

### Requirement: Self-contained units
The generated unit SHALL use absolute paths to the Python interpreter and `grid-fleet` script and SHALL set a `PATH` captured at install time so `ssh` and its helpers resolve under a minimal scheduler environment.

#### Scenario: Minimal environment
- **WHEN** the scheduler runs the unit with only its configured environment
- **THEN** `ssh` and the interpreter are found

#### Scenario: claude not on the recorded PATH
- **WHEN** `install` (plan or apply) runs and `claude` cannot be found on the `PATH` that will be recorded in the unit, and `GRID_FLEET_CLAUDE_BIN` does not name an existing executable
- **THEN** it prints a warning naming the fix (re-run with the directory containing `claude` on `PATH`) and still proceeds, because `collect` works without `claude` and only reports `sessions: null`

### Requirement: Idempotent and reversible
Re-running install with the same inputs SHALL be a no-op, with different inputs SHALL update in place, and `install --uninstall` SHALL remove the timer files and restore the statusLine, and SHALL leave the config's `interval_s`, `hub` and `account` untouched (they are the user's settings, not timer state).

#### Scenario: Second run
- **WHEN** `install --apply` is run twice with the same settings
- **THEN** the second run reports nothing to change

#### Scenario: Uninstall
- **WHEN** `install --uninstall` is confirmed
- **THEN** the timer is unloaded and its files removed, and `statusLine.command` is restored to its saved original

#### Scenario: Uninstall keeps the config keys
- **WHEN** `install --uninstall` is confirmed after an install that wrote `hub`, `account` and `interval_s`, and no statusLine is restored
- **THEN** the config file is byte-identical to before the uninstall
- **AND** when a statusLine is restored, the only change to the config is that the `statusline_original` slot, if it held the restored original, becomes null

### Requirement: Confirmed statusLine change
The statusLine tap SHALL be installed only by `install --statusline`, which SHALL print the exact before and after of `statusLine.command` in `~/.claude/settings.json`, require explicit confirmation, back up the file, preserve all other settings, write atomically, and save the original command so it can be restored.

#### Scenario: Existing statusLine
- **WHEN** settings.json has a statusLine command and the user confirms
- **THEN** the command becomes the tap wrapping the original, all other keys are unchanged, and a backup exists

#### Scenario: Declined
- **WHEN** the user declines the confirmation
- **THEN** settings.json is byte-identical

#### Scenario: No statusLine configured
- **WHEN** settings.json has no statusLine
- **THEN** the diff shows a tap with no original command and still requires confirmation

#### Scenario: Never silent
- **WHEN** any command other than `install --statusline` runs
- **THEN** `~/.claude/settings.json` is not modified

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
