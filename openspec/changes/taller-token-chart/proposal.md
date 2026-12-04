## Why

The `OUTPUT TOKENS / DAY (7d)` panel draws one row of single-character bars and one row of dates, whatever its height. The panel's height follows the subagent leaderboard beside it, so most of the chart column is blank and days of similar size look the same.

## What Changes

Reviewed: the maintainer approved the shape below on 2026-12-04 and asked for it to be built; see the `Decided:` entries in `design.md`.

```
OUTPUT TOKENS / DAY (7d)   max 3M
            █
            █     █
            █  ▅  █
      ▂     █  █  █
▁  ▄  █  ▁  █  █  █
28 29 30 01 02 03 04
```

- When the panel has three or more content rows, the chart fills all of them: one column per day, bars stacked over a day-of-month label row.
- The peak stays in words: in the panel's header rule where it fits, otherwise on the chart's first row.
- With two content rows the chart is drawn as before, and on narrow terminals it is still left out.
- The panel is no taller, and the hosts table, limits strip and leaderboard are unchanged.

## Non-goals

- Making the panel taller, or taking rows or columns from anything else.
- Wider bars, a y-axis, gridlines or per-day figures.
- Changing which days are shown or how they are summed across hosts.
- Showing the chart on terminals where it is left out today.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `hub-view-tui`: adds a requirement for the output-token chart.

## Impact

- Code: `grid_fleet/view.py` and its tests.
- Docs: the example screen in `README.md`.
- No snapshot, hub or config change. No new dependencies.
