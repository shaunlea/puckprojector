import re
import unittest

from build_site import add_slugs, check_players, name_slug, render_page, render_row


def player(name="Sam Example", teams=("EDM",)):
    """Build a fake player record shaped like top_players() output."""
    return {
        "player_id": 8478402,
        "name": name,
        "slug": "samexample",
        "position": "C",
        "teams": list(teams),
        "games_played": 20,
        "goals": 10,
        "assists": 30,
        "points": 40,
        "p_goals": 42,
        "p_assists": 126,
        "p_points": 168,
        "recent_points": 5,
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
            ["1", '<a href="samexample">Sam Example</a>', "EDM", "C", "20", "10", "30", "40", "84", "42", "126", "168", ""],
        )

    def test_name_links_to_bio_page(self):
        self.assertIn('<a href="samexample">Sam Example</a>', render_row(1, player()))

    def test_traded_player_shows_both_teams_alphabetically(self):
        self.assertIn("<td>DET/MTL</td>", render_row(1, player(teams=["MTL", "DET"])))

    def test_position_follows_team(self):
        for code, label in [("C", "C"), ("L", "LW"), ("R", "RW"), ("D", "D")]:
            row = render_row(1, dict(player(), position=code))
            self.assertIn(f"<td>EDM</td><td>{label}</td>", row)

    def test_special_characters_are_escaped(self):
        row = render_row(1, player(name="A <b> & B"))
        self.assertIn("A &lt;b&gt; &amp; B", row)

    def test_streak_icon_is_in_the_last_cell(self):
        row = render_row(1, dict(player(), recent_points=8))
        self.assertIn('<use href="#fire"/></svg></td></tr>', row)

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
        self.assertIn("pPoints</th>\n          <th>Streak</th>", page)

    def test_only_team_and_position_have_filters(self):
        page = render_page([player()], "today")
        self.assertEqual(re.findall(r"<th data-filter>(.*?)</th>", page), ["Team", "Position"])

    def test_no_notes_column_when_nobody_is_on_record_pace(self):
        page = render_page([player()], "22 December 2026, 06:30 UTC")
        self.assertNotIn('class="record"', page)
        self.assertIn('<div class="sheet">', page)

    def test_record_note_is_in_the_players_own_row(self):
        star = dict(player("Record Breaker"), p_goals=95, p_points=221)
        page = render_page([star, player()], "22 December 2026, 06:30 UTC")
        self.assertIn('<th class="record"', page)
        [star_row] = [line for line in page.splitlines() if "Record Breaker" in line]
        self.assertIn("On pace for 95 goals", star_row)
        self.assertEqual(page.count('<td class="record"></td>'), 1)  # the other player


if __name__ == "__main__":
    unittest.main()
