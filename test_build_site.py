import re
import unittest

from build_site import render_page, render_row


def player(name="Sam Example", teams=("EDM",)):
    """Build a fake player record shaped like top_players() output."""
    return {
        "name": name,
        "teams": list(teams),
        "games_played": 20,
        "goals": 10,
        "assists": 30,
        "points": 40,
        "p_goals": 42,
        "p_assists": 126,
        "p_points": 168,
    }


class TestRenderRow(unittest.TestCase):
    def test_columns_in_order(self):
        row = render_row(player())
        values = re.findall(r"<td[^>]*>(.*?)</td>", row)
        self.assertEqual(
            values,
            ["Sam Example", "EDM", "20", "10", "30", "40", "84", "42", "126", "168"],
        )

    def test_traded_player_shows_both_teams_alphabetically(self):
        self.assertIn("<td>DET/MTL</td>", render_row(player(teams=["MTL", "DET"])))

    def test_special_characters_are_escaped(self):
        row = render_row(player(name="A <b> & B"))
        self.assertIn("A &lt;b&gt; &amp; B", row)

    def test_accented_names_are_kept(self):
        self.assertIn("Tim Stützle", render_row(player(name="Tim Stützle")))


class TestRenderPage(unittest.TestCase):
    def test_page_contains_rows_and_update_time(self):
        page = render_page([player(), player(name="Other Person")], "18 December 2026, 06:00 GMT")
        self.assertEqual(page.count("<tr>"), 3)  # header row + 2 players
        self.assertIn("Updated 18 December 2026, 06:00 GMT", page)
        self.assertIn("pGames (84)", page)


if __name__ == "__main__":
    unittest.main()
