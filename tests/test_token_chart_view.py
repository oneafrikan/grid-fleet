"""The tall output-token chart (change `taller-token-chart`): view.render's left panel column
when it has three or more content rows.

Synthetic snapshots only; all names and figures are invented. These tests verify my own work
only; independent verification is qa-engineer's.
"""

import tempfile
import unittest

from grid_fleet import hub, view
from helpers.synthetic_snapshot import (NOW, NULL, agent_row, by_day_rows, make_agents,
                                        make_snapshot, make_tokens, write_inbox_file)

TITLE = "OUTPUT TOKENS / DAY (7d)"
FIRST_DAY = "2026-11-28"  # runs into December, so the day-of-month labels wrap
# Chosen so that five bar rows reproduce the approved shape exactly.
SHAPE = [0, 160000, 640000, 0, 3000000, 1500000, 2400000]
UNI = "▁▂▃▄▅▆▇█"


class ChartCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state_dir = self.tmp.name

    def fleet(self, values=SHAPE, agents=6, first=FIRST_DAY, host="alpha"):
        """One fresh host. `agents` leaderboard rows give the panel that many content rows."""
        tokens = NULL if values is None else make_tokens(by_day_rows(first, values))
        rows = [agent_row("agent%d" % k, 20 - k, 1000) for k in range(agents)]
        write_inbox_file(self.state_dir, host + ".json",
                         make_snapshot(host, tokens=tokens, agents=make_agents(*rows)), NOW - 180)

    def lines(self, width=140, height=40, ascii_mode=False, color=True):
        return view.render(hub.read_hub(self.state_dir, NOW), width, height, ascii_mode, color)

    def text(self, **kw):
        return view.plain_text(self.lines(**kw))

    def panel(self, **kw):
        """(header rule, left column cells of each content row, trailing blanks stripped)."""
        texts = self.text(**kw)
        v = "|" if kw.get("ascii_mode") else "│"
        start = next(i for i, t in enumerate(texts) if TITLE in t)
        left = []
        for t in texts[start + 1:]:
            if not t.startswith(v):
                break  # the closing rule
            if v == "|" and t.startswith("|-"):
                break  # ASCII junctions are `+`, but be strict about where the panel ends
            left.append(t.split(v)[1].rstrip())
        return texts[start], left


class TestApprovedShape(ChartCase):
    def test_wide_terminal_draws_the_approved_shape(self):
        self.fleet()
        head, left = self.panel()
        self.assertIn(TITLE + "   max 3M ", head)
        self.assertEqual(left, [
            "             █",
            "             █     █",
            "             █  ▅  █",
            "       ▂     █  █  █",
            " ▁  ▄  █  ▁  █  █  █",
            " 28 29 30 01 02 03 04",
        ])

    def test_column_too_narrow_for_the_title_puts_the_peak_on_its_own_row(self):
        self.fleet()
        head, left = self.panel(width=80, height=24)
        self.assertNotIn("max", head)
        self.assertEqual(left[0], " max 3M")
        self.assertEqual(len(left), 6)  # same height as the leaderboard
        self.assertEqual(left[-1], " 28 29 30 01 02 03 04")
        self.assertEqual(left[1], "             █     ▂")  # the peak still fills the top row

    def test_the_chart_fills_every_content_row_the_leaderboard_has(self):
        for agents in (3, 4, 5, 8):
            self.fleet(agents=agents)
            for width in (80, 140):
                _, left = self.panel(width=width, height=40)
                self.assertEqual(len(left), agents)
                self.assertTrue(all(row for row in left), left)  # no blank rows left over

    def test_three_content_rows_at_narrow_column_keep_one_bar_row(self):
        self.fleet(agents=3)
        _, left = self.panel(width=80, height=40)
        self.assertEqual(left, [" max 3M", " ▁  ▂  ▃  ▁  █  ▅  ▆", " 28 29 30 01 02 03 04"])

    def test_date_labels_are_dim_and_bars_are_plain(self):
        self.fleet()
        lines = self.lines()
        self.assertTrue(any(("28 29 30 01 02 03 04", view.DIM) in ln for ln in lines))
        self.assertTrue(any(("▁  ▄  █  ▁  █  █  █", view.PLAIN) in ln for ln in lines))


class TestPanelIsNoTaller(ChartCase):
    def test_only_the_left_column_and_its_title_change(self):
        # The same fleet with different per-day figures: every other cell must be identical.
        for width, height in ((80, 24), (100, 30), (140, 40), (80, 18)):
            self.fleet()
            with_data = self.text(width=width, height=height)
            self.fleet(values=[0] * 7)
            without = self.text(width=width, height=height)
            self.assertEqual(len(with_data), len(without))
            for a, b in zip(with_data, without):
                if TITLE in a:
                    self.assertEqual(a.split("┬", 1)[1], b.split("┬", 1)[1])
                elif a.count("│") == 3:  # a panel content row
                    self.assertEqual(a.split("│")[2], b.split("│")[2])
                else:
                    self.assertEqual(a, b)

    def test_two_content_rows_stay_as_before(self):
        # A one-row leaderboard leaves two content rows: glyph row + date range, as before.
        self.fleet(agents=1)
        head, left = self.panel()
        self.assertNotIn("max", head)
        self.assertEqual(left, [" ▁ ▂ ▃ ▁ █ ▅ ▆  max 3M", " 11-28 ............ 12-04"])

    def test_a_short_terminal_with_two_content_rows_stays_as_before(self):
        self.fleet(host="alpha")
        self.fleet(host="beta")
        _, left = self.panel(width=80, height=17)
        self.assertEqual(len(left), 2)
        self.assertIn("max 6M", left[0])
        self.assertIn("11-28", left[1])

    def test_a_narrow_terminal_still_has_no_chart(self):
        self.fleet()
        out = "\n".join(self.text(width=view.SIDE_BY_SIDE_MIN_WIDTH - 1))
        self.assertNotIn(TITLE, out)
        self.assertNotIn("max", out)


class TestScaling(ChartCase):
    def column(self, left, i):
        """Cells of day column `i`, top bar row first (peak row and date row excluded)."""
        bars = [r for r in left[:-1] if "max" not in r]
        at = 1 + 3 * i
        return [r[at] if len(r) > at else " " for r in bars]

    def test_zero_and_tiny_days_are_distinct(self):
        self.fleet(values=[0, 1, hub.MAX_COUNT, 0, 0, 0, 0])
        _, left = self.panel()
        self.assertEqual(self.column(left, 0), [" "] * 4 + ["▁"])
        self.assertEqual(self.column(left, 1), [" "] * 4 + ["▂"])
        self.assertEqual(self.column(left, 2), ["█"] * 5)

    def test_all_zero_is_a_flat_baseline_with_max_zero(self):
        self.fleet(values=[0] * 7)
        head, left = self.panel()
        self.assertIn("max 0 ", head)
        self.assertEqual(left[:-2], [""] * 4)
        self.assertEqual(left[-2], " ▁  ▁  ▁  ▁  ▁  ▁  ▁")

    def test_heights_never_decrease_as_values_increase(self):
        values = [1, 2, 5, 11, 12, 30, 31]
        self.fleet(values=values, agents=8)
        _, left = self.panel()

        def height(i):
            return sum(0 if c == " " else UNI.index(c) + 1 for c in self.column(left, i))

        heights = [height(i) for i in range(len(values))]
        self.assertEqual(heights, sorted(heights))
        self.assertGreater(heights[0], 1)                  # non-zero is above the baseline
        self.assertEqual(heights[-1], 8 * (len(left) - 1))  # the peak is the full height

    def test_fewer_than_seven_days_show_what_there_is(self):
        self.fleet(values=[2, 4], first="2026-10-20")
        _, left = self.panel()
        self.assertEqual(left[-1], " 20 21")
        self.assertEqual(self.column(left, 1), ["█"] * 5)
        self.fleet(values=[2], first="2026-10-21")
        _, left = self.panel()
        self.assertEqual(left[-1], " 21")

    def test_no_data_says_so_and_draws_nothing(self):
        self.fleet(values=None)
        for width in (80, 140):
            head, left = self.panel(width=width)
            self.assertEqual(left[0], " no data")
            self.assertEqual(left[1:], [""] * 5)
            self.assertNotIn("max", head)

    def test_huge_values_keep_the_peak_whole(self):
        # Two hosts at the believable ceiling: the widest peak a real hub can produce here.
        for host in ("alpha", "beta"):
            self.fleet(values=[hub.MAX_COUNT, 1, 0, 0, 0, 0, hub.MAX_COUNT], host=host)
        want = "max " + view.fmt_tokens(2 * hub.MAX_COUNT)
        for width in (view.SIDE_BY_SIDE_MIN_WIDTH, 80, 140):
            texts = self.text(width=width)
            self.assertIn(want, "\n".join(texts))
            self.assertTrue(all(len(t) == width for t in texts))


class TestModes(ChartCase):
    def test_ascii_mode(self):
        self.fleet()
        texts = self.text(ascii_mode=True)
        self.assertTrue(all(ord(c) < 128 for c in "\n".join(texts)))
        head, left = self.panel(ascii_mode=True)
        self.assertIn("max 3M", head)
        self.assertEqual(left, [
            "             #",
            "             #     #",
            "             #  =  #",
            "       .     #  #  #",
            " _  -  #  _  #  #  #",
            " 28 29 30 01 02 03 04",
        ])

    def test_no_colour_keeps_the_peak_in_words(self):
        self.fleet()
        lines = self.lines(width=80, height=24, color=False)
        for ln in lines:
            for _, tag in ln:
                self.assertIn(tag, (view.PLAIN, view.BOLD))
        self.assertIn("max 3M", "\n".join(view.plain_text(lines)))


class TestEverySize(ChartCase):
    def test_no_line_exceeds_the_terminal_and_the_peak_is_never_cut(self):
        cases = ((SHAPE, 8), ([999949] * 7, 8), ([hub.MAX_COUNT] * 7, 3), ([5], 8), (None, 8))
        for values, agents in cases:
            self.fleet(values=values, agents=agents)
            for width in list(range(60, 112)) + [139, 140, 200]:
                for height in (16, 17, 18, 20, 24, 40):
                    for ascii_mode in (False, True):
                        texts = self.text(width=width, height=height, ascii_mode=ascii_mode)
                        where = (values, width, height, ascii_mode)
                        self.assertLessEqual(len(texts), height, where)
                        self.assertTrue(all(len(t) == width for t in texts), where)
                        out = "\n".join(texts)
                        if values and TITLE in out:
                            peak = "max " + view.fmt_tokens(max(values))
                            self.assertEqual(out.count(peak), 1, where)


if __name__ == "__main__":
    unittest.main()
