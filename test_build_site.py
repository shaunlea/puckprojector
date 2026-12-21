import re
import unittest

from build_site import add_slugs, check_players, name_slug, render_page, render_row


def player(name="Sam Example", teams=("EDM",)):
    """Build a fake player record shaped like top_players() output."""
    return {
        "player_id": 8478402,
        "name": name,
        "slug": "samexample",
        "teams": list(teams),
        "games_played": 20,
        "goals": 10,
        "assists": 30,
        "points": 40,
        "p_goals": 42,
        "p_assists": 126,
        "p_points": 168,
    }


class TestSlugs(unittest.TestCase):
    def test_name_becomes_address(self):
        self.assertEqual(name_slug("Connor McDavid"), "connormcdavid")

    def test_accents_and_punctuation_are_removed(self):
        self.assertEqual(name_slug("Tim Stützle"), "timstutzle")
        self.assertEqual(name_slug("Ryan O'Reilly"), "ryanoreilly")
        self.assertEqual(name_slug("Ryan Nugent-Hopkins"), "ryannugenthopkins")
        self.assertEqual(name_slug("Jørgen Łukasz"), "jorgenlukasz")

    def test_shared_name_gets_player_id_whatever_the_table_order(self):
        older = dict(player("Elias Pettersson"), player_id=8480012)
        younger = dict(player("Elias Pettersson"), player_id=8483678)
        for players in ([older, younger], [younger, older]):
            add_slugs(players)
            self.assertEqual(older["slug"], "eliaspettersson")
            self.assertEqual(younger["slug"], "eliaspettersson-8483678")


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
            ["1", '<a href="samexample">Sam Example</a>', "", "EDM", "20", "10", "30", "40", "84", "42", "126", "168"],
        )

    def test_name_links_to_bio_page(self):
        self.assertIn('<a href="samexample">Sam Example</a>', render_row(1, player()))

    def test_traded_player_shows_both_teams_alphabetically(self):
        self.assertIn("<td>DET/MTL</td>", render_row(1, player(teams=["MTL", "DET"])))

    def test_special_characters_are_escaped(self):
        row = render_row(1, player(name="A <b> & B"))
        self.assertIn("A &lt;b&gt; &amp; B", row)

    def test_form_up_arrow(self):
        row = render_row(1, player(), moved=5)
        self.assertIn('<td class="form" data-value="5"><span class="up" role="img" '
                      'aria-label="Up 5 places since yesterday"', row)
        self.assertIn("&#9650;", row)

    def test_form_down_arrow(self):
        row = render_row(9, player(), moved=-3)
        self.assertIn('data-value="-3"><span class="down"', row)
        self.assertIn('aria-label="Down 3 places since yesterday"', row)
        self.assertIn("&#9660;", row)

    def test_form_small_move_is_blank_but_still_sortable(self):
        self.assertIn('<td class="form" data-value="2"></td>', render_row(1, player(), moved=2))

    def test_form_newcomer_is_blank(self):
        self.assertIn('<td class="form" data-value="0"></td>', render_row(1, player(), moved=None))

    def test_accented_names_are_kept(self):
        self.assertIn("Tim Stützle", render_row(1, player(name="Tim Stützle")))


class TestRenderPage(unittest.TestCase):
    def test_page_contains_rows_and_update_time(self):
        page = render_page([player(), player(name="Other Person")], "18 December 2026, 06:00 UTC")
        self.assertEqual(page.count("<tr>"), 3)  # header row + 2 players
        self.assertIn('<td class="rank">2</td><td><a href="samexample">Other Person</a></td>', page)
        self.assertIn("Updated 18 December 2026, 06:00 UTC", page)
        self.assertIn("<th class=\"proj\">pGames</th>", page)
        self.assertIn("<th>Player Name</th>", page)
        self.assertNotIn("pGames (", page)
        self.assertIn("<th>Player Name</th>\n          <th>Form</th>", page)

    def test_form_compares_with_baseline(self):
        first = dict(player(), player_id=1)
        second = dict(player(), player_id=2)
        # Player 2 was 1st yesterday and player 1 was 5th.
        baseline = {"date": "2026-12-20", "ranking": [2, 3, 4, 5, 1]}
        page = render_page([first, second], "21 December 2026, 06:30 UTC", baseline)
        self.assertIn('aria-label="Up 4 places since yesterday"', page)  # 5th -> 1st
        self.assertIn('<td class="form" data-value="-1"></td>', page)    # 1st -> 2nd


if __name__ == "__main__":
    unittest.main()
