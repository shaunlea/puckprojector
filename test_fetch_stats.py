import unittest

from fetch_stats import add_projections, combine_players, top_players


def row(player_id, first, last, team, gp, g, a):
    """Build a fake API row shaped like the club-stats 'skaters' entries."""
    return {
        "playerId": player_id,
        "firstName": {"default": first},
        "lastName": {"default": last},
        "positionCode": "D",
        "team": team,
        "gamesPlayed": gp,
        "goals": g,
        "assists": a,
        "points": g + a,
    }


class TestCombinePlayers(unittest.TestCase):
    def test_traded_player_stats_are_added_together(self):
        rows = [
            row(1, "Sam", "Example", "TOR", 10, 3, 4),
            row(1, "Sam", "Example", "EDM", 5, 1, 2),
        ]
        [player] = combine_players(rows)
        self.assertEqual(player["teams"], ["TOR", "EDM"])
        self.assertEqual(player["position"], "D")
        self.assertEqual(player["games_played"], 15)
        self.assertEqual(player["goals"], 4)
        self.assertEqual(player["assists"], 6)
        self.assertEqual(player["points"], 10)

    def test_different_players_stay_separate(self):
        rows = [row(1, "A", "One", "TOR", 10, 1, 1), row(2, "B", "Two", "TOR", 10, 2, 2)]
        self.assertEqual(len(combine_players(rows)), 2)


class TestAddProjections(unittest.TestCase):
    def test_projected_points_are_goals_plus_assists(self):
        # 1 goal and 1 assist in 8 games: each projects to 10.5, rounded to 11.
        # Projecting the 2 points directly would give 21, but we want 11 + 11.
        [player] = combine_players([row(1, "Sam", "Example", "EDM", 8, 1, 1)])
        add_projections(player)
        self.assertEqual(player["p_goals"], 11)
        self.assertEqual(player["p_assists"], 11)
        self.assertEqual(player["p_points"], 22)


class TestTopPlayers(unittest.TestCase):
    def test_chosen_by_points_but_ordered_by_projection(self):
        players = combine_players([
            row(1, "Many", "Games", "TOR", 40, 10, 30),  # 40 pts -> projects 84
            row(2, "Few", "Games", "EDM", 10, 5, 10),    # 15 pts -> projects 126
            row(3, "Hot", "Start", "BOS", 1, 2, 2),      # 4 pts -> projects 336
        ])
        result = top_players(players, count=2)
        # "Hot Start" has the best projection but too few points to make the top 2.
        self.assertEqual([p["name"] for p in result], ["Few Games", "Many Games"])
        self.assertEqual(result[0]["p_points"], 126)


if __name__ == "__main__":
    unittest.main()
