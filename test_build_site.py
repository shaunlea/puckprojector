import re
import unittest

from build_site import check_players, render_page, render_row


def player(name="Sam Example", teams=("EDM",)):
    """Build a fake player record shaped like top_players() output."""
    return {
        "player_id": 8478402,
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


class TestCheckPlayers(unittest.TestCase):
    def test_full_list_passes(self):
        check_players([player() for _ in range(100)])  # no error

    def test_too_few_players_fails(self):
        with self.assertRaises(ValueError):
            check_players([player() for _ in range(99)])

    def test_all_zero_points_fails(self):
        nobody = dict(player(), points=0)
        with self.assertRaises(ValueError):
            check_players([nobody] * 100)


class TestRenderRow(unittest.TestCase):
    def test_columns_in_order(self):
        row = render_row(1, player())
        values = re.findall(r"<td[^>]*>(.*?)</td>", row)
        self.assertEqual(
            values,
            ["1", '<a href="players/8478402.html">Sam Example</a>', "EDM", "20", "10", "30", "40", "84", "42", "126", "168"],
        )

    def test_name_links_to_bio_page(self):
        self.assertIn('<a href="players/8478402.html">Sam Example</a>', render_row(1, player()))

    def test_traded_player_shows_both_teams_alphabetically(self):
        self.assertIn("<td>DET/MTL</td>", render_row(1, player(teams=["MTL", "DET"])))

    def test_special_characters_are_escaped(self):
        row = render_row(1, player(name="A <b> & B"))
        self.assertIn("A &lt;b&gt; &amp; B", row)

    def test_accented_names_are_kept(self):
        self.assertIn("Tim Stützle", render_row(1, player(name="Tim Stützle")))


class TestRenderPage(unittest.TestCase):
    def test_page_contains_rows_and_update_time(self):
        page = render_page([player(), player(name="Other Person")], "18 December 2026, 06:00 UTC")
        self.assertEqual(page.count("<tr>"), 3)  # header row + 2 players
        self.assertIn('<td class="rank">2</td><td><a href="players/8478402.html">Other Person</a></td>', page)
        self.assertIn("Updated 18 December 2026, 06:00 UTC", page)
        self.assertIn("<th class=\"proj\">pGames</th>", page)
        self.assertIn("<th>Player Name</th>", page)
        self.assertNotIn("pGames (", page)


if __name__ == "__main__":
    unittest.main()
