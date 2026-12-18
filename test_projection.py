import unittest

from projection import project


class TestProject(unittest.TestCase):
    def test_example_from_spec(self):
        # 40 points in 20 games -> 2 per game -> 168 over 84 games.
        self.assertEqual(project(40, 20), 168)

    def test_rounds_down_below_half(self):
        # 1 / 9 * 84 = 9.33...
        self.assertEqual(project(1, 9), 9)

    def test_rounds_up_above_half(self):
        # 1 / 5 * 84 = 16.8
        self.assertEqual(project(1, 5), 17)

    def test_exact_half_rounds_up(self):
        # 1 / 8 * 84 = 10.5
        self.assertEqual(project(1, 8), 11)

    def test_zero_stat(self):
        self.assertEqual(project(0, 30), 0)

    def test_zero_games_played(self):
        self.assertEqual(project(0, 0), 0)

    def test_full_season_played(self):
        self.assertEqual(project(50, 84), 50)


if __name__ == "__main__":
    unittest.main()
