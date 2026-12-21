import unittest

from form import form_arrow, next_rankings, places_moved


class TestNextRankings(unittest.TestCase):
    def test_first_build_ever_has_no_baseline(self):
        data = next_rankings("2026-12-21", [1, 2, 3], None)
        self.assertEqual(data, {"date": "2026-12-21", "ranking": [1, 2, 3], "baseline": None})

    def test_new_day_compares_with_previous_day(self):
        previous = {"date": "2026-12-20", "ranking": [2, 1, 3], "baseline": None}
        data = next_rankings("2026-12-21", [1, 2, 3], previous)
        self.assertEqual(data["baseline"], {"date": "2026-12-20", "ranking": [2, 1, 3]})
        self.assertEqual(data["ranking"], [1, 2, 3])

    def test_second_build_same_day_keeps_the_baseline(self):
        # e.g. the 09:27 backup after the 06:27 build: nothing has changed,
        # but the arrows should still compare with yesterday.
        yesterday = {"date": "2026-12-20", "ranking": [2, 1, 3]}
        previous = {"date": "2026-12-21", "ranking": [1, 2, 3], "baseline": yesterday}
        data = next_rankings("2026-12-21", [1, 2, 3], previous)
        self.assertEqual(data["baseline"], yesterday)

    def test_gap_of_several_days_compares_with_last_build(self):
        previous = {"date": "2026-12-15", "ranking": [3, 2, 1], "baseline": None}
        data = next_rankings("2026-12-21", [1, 2, 3], previous)
        self.assertEqual(data["baseline"]["date"], "2026-12-15")

    def test_broken_file_is_ignored(self):
        for broken in ([], "oops", {"date": 5}, {"ranking": [1]}, {"date": "2026-12-20", "ranking": "x"}):
            self.assertIsNone(next_rankings("2026-12-21", [1], broken)["baseline"], broken)

    def test_broken_baseline_in_same_day_file_is_ignored(self):
        previous = {"date": "2026-12-21", "ranking": [1], "baseline": "oops"}
        self.assertIsNone(next_rankings("2026-12-21", [1], previous)["baseline"])


class TestPlacesMoved(unittest.TestCase):
    baseline = {"date": "2026-12-20", "ranking": [10, 20, 30, 40, 50]}

    def test_moved_up(self):
        # Player 50 was 5th, now 1st.
        self.assertEqual(places_moved(50, 1, self.baseline), 4)

    def test_moved_down(self):
        # Player 10 was 1st, now 4th.
        self.assertEqual(places_moved(10, 4, self.baseline), -3)

    def test_no_change(self):
        self.assertEqual(places_moved(30, 3, self.baseline), 0)

    def test_new_to_the_top_100(self):
        self.assertIsNone(places_moved(99, 2, self.baseline))

    def test_no_baseline(self):
        self.assertIsNone(places_moved(10, 1, None))


class TestFormArrow(unittest.TestCase):
    def test_three_or_more_places(self):
        self.assertEqual(form_arrow(3), "up")
        self.assertEqual(form_arrow(12), "up")
        self.assertEqual(form_arrow(-3), "down")
        self.assertEqual(form_arrow(-12), "down")

    def test_small_moves_get_no_arrow(self):
        for moved in (-2, -1, 0, 1, 2):
            self.assertEqual(form_arrow(moved), "", moved)

    def test_newcomer_gets_no_arrow(self):
        self.assertEqual(form_arrow(None), "")


if __name__ == "__main__":
    unittest.main()
