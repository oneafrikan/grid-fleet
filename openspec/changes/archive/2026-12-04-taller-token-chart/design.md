## Context

`view` renders the panel in whatever rows the hosts table leaves free. The leaderboard sets the number of content rows (at least two); the chart column used two of them.

## Decisions

- Decided (maintainer, 2026-12-04): the tall chart takes the shape shown in `proposal.md` (one column per day, a day-of-month label row, `max <value>` after the title), and is to be built.
- Decided: the leaderboard still sets the panel height. The chart fills it from three content rows; with two it keeps the earlier glyph row and first/last date.
- Decided: columns are one cell wide, three cells apart, so seven days need 21 cells and fit the narrowest chart column (30).
- Decided: `max <value>` follows the title when the header rule has room for both. Otherwise (for example at 80 columns) it takes the first content row, at the cost of one bar row. Shortening the title or cutting the figure were rejected.
- Decided: each bar row holds eight levels (the existing glyph ramp, Unicode or ASCII). A zero day is one level, any other day at least two, and the peak fills every bar row. Integer maths only.
- Decided: dates are day of month only; the month is not shown in the tall form.
- Decided: days no fresh host reported get no column, as before, so a gap shows only in the labels.

## Risks / Trade-offs

- The difference between a zero day and a very small one is one eighth of a cell on the baseline, as in the two-row form.
- ASCII levels are glyph shapes rather than true heights, so a partly filled top cell is approximate.
