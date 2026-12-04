Verify command: `/usr/bin/python3 -m unittest discover -s tests` on macOS (system Python 3.9), `python3 -m unittest discover -s tests` on Linux. All test fixtures are synthetic.

## 1. Tall output-token chart

Files: `grid_fleet/view.py`, `tests/test_token_chart_view.py` (new), `tests/test_leaderboard_view.py`, `README.md`. Acceptance: every scenario in `specs/hub-view-tui/spec.md` has a passing test.

- [x] 1.1 Write failing render tests for the approved shape, peak placement, panel height, scaling, ASCII, no colour and a size sweep from 60x16
- [x] 1.2 Draw the tall chart from three content rows, keeping the two-row form below that; verify with the tests
- [x] 1.3 Update the README example screen to match what the view renders
- [x] 1.4 HUMAN: look at the chart in a real terminal against a real fleet (2026-12-04, maintainer: looks right)
