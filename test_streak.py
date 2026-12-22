import unittest

from streak import COLOURS, ICONS, recent_points, render_icons, render_streak_cell, streak_icon


def games(*points):
    return {"last5Games": [{"points": p} for p in points]}


class TestRecentPoints(unittest.TestCase):
    def test_adds_up_the_last_five_games(self):
        self.assertEqual(recent_points(games(2, 2, 3, 1, 1), 39), 9)

    def test_fewer_than_five_games_this_season(self):
        self.assertIsNone(recent_points(games(2, 2, 3, 1, 1), 4))
        self.assertIsNone(recent_points(games(3, 3), 5))
        self.assertIsNone(recent_points({}, 39))


class TestStreakIcon(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(
            [streak_icon(p) for p in (0, 2, 3, 6, 7, 12, None)],
            ["icicle", "icicle", "", "", "fire", "fire", ""],
        )


class TestRender(unittest.TestCase):
    def test_hot_and_cold_cells(self):
        hot = render_streak_cell(9)
        self.assertIn('data-value="9"', hot)
        self.assertIn('<use href="#fire"/>', hot)
        self.assertIn('aria-label="9 points in the last 5 games"', hot)
        cold = render_streak_cell(1)
        self.assertIn('<use href="#icicle"/>', cold)
        self.assertIn('aria-label="1 point in the last 5 games"', cold)

    def test_in_between_is_blank_but_still_sortable(self):
        self.assertEqual(render_streak_cell(5), '<td class="streak" data-value="5"></td>')
        self.assertEqual(render_streak_cell(None), '<td class="streak" data-value="0"></td>')

    def test_drawings_are_10_by_10_with_known_colours(self):
        for name, grid in ICONS.items():
            self.assertEqual([len(line) for line in grid], [10] * 10, name)
            self.assertLessEqual(set("".join(grid)) - {"."}, set(COLOURS), name)
            self.assertIn(f'<symbol id="{name}"', render_icons())


if __name__ == "__main__":
    unittest.main()
