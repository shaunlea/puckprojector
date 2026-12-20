import unittest

from player_pages import (
    birthplace,
    draft_text,
    nhl_seasons,
    ordinal,
    render_player_page,
    season_label,
    size_text,
    trophies,
)


def season(season_id, league="NHL", game_type=2, team="Edmonton Oilers", sequence=1, points=10):
    """Build a fake seasonTotals row."""
    return {
        "season": season_id,
        "leagueAbbrev": league,
        "gameTypeId": game_type,
        "sequence": sequence,
        "teamName": {"default": team},
        "gamesPlayed": 20,
        "goals": 4,
        "assists": points - 4,
        "points": points,
        "plusMinus": 2,
        "pim": 6,
    }


def profile(**changes):
    """Build a fake player profile shaped like /v1/player/{id}/landing."""
    data = {
        "firstName": {"default": "Sam"},
        "lastName": {"default": "Example"},
        "sweaterNumber": 97,
        "position": "C",
        "shootsCatches": "L",
        "fullTeamName": {"default": "Edmonton Oilers"},
        "birthDate": "1997-01-13",
        "birthCity": {"default": "Richmond Hill"},
        "birthStateProvince": {"default": "ON"},
        "birthCountry": "CAN",
        "heightInInches": 73,
        "heightInCentimeters": 185,
        "weightInPounds": 194,
        "weightInKilograms": 88,
        "draftDetails": {"year": 2015, "teamAbbrev": "EDM", "round": 1, "pickInRound": 1, "overallPick": 1},
        "headshot": "https://assets.nhle.com/mugs/nhl/20262027/EDM/1.png",
        "seasonTotals": [
            season(20162017, points=100),
            season(20152016, points=48),
            season(20142015, league="OHL"),
            season(20152016, game_type=3),
        ],
        "careerTotals": {"regularSeason": {"gamesPlayed": 40, "goals": 8, "assists": 140, "points": 148, "plusMinus": 4, "pim": 12}},
        "awards": [
            {"trophy": {"default": "Hart Memorial Trophy"}, "seasons": [{"seasonId": 20202021}, {"seasonId": 20162017}]},
        ],
    }
    data.update(changes)
    return data


class TestSmallFormatters(unittest.TestCase):
    def test_ordinal(self):
        self.assertEqual([ordinal(n) for n in (1, 2, 3, 4, 11, 12, 13, 21, 22, 101, 111)],
                         ["1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd", "101st", "111th"])

    def test_season_label(self):
        self.assertEqual(season_label(20152016), "2015–16")
        self.assertEqual(season_label(19992000), "1999–00")

    def test_draft_text(self):
        self.assertEqual(draft_text(profile()), "2015 by EDM: round 1, 1st overall")

    def test_undrafted(self):
        p = profile()
        del p["draftDetails"]
        self.assertEqual(draft_text(p), "Undrafted")

    def test_birthplace_skips_missing_parts(self):
        p = profile()
        del p["birthStateProvince"]
        self.assertEqual(birthplace(p), "Richmond Hill, CAN")

    def test_size(self):
        self.assertEqual(size_text(profile()), "185 cm, 88 kg (6 ft 1 in, 194 lb)")


class TestCareer(unittest.TestCase):
    def test_only_nhl_regular_seasons_oldest_first(self):
        rows = nhl_seasons(profile())
        self.assertEqual([r["season"] for r in rows], [20152016, 20162017])

    def test_traded_season_keeps_team_order(self):
        p = profile(seasonTotals=[
            season(20202021, team="Second Team", sequence=2),
            season(20202021, team="First Team", sequence=1),
        ])
        self.assertEqual([r["teamName"]["default"] for r in nhl_seasons(p)], ["First Team", "Second Team"])

    def test_trophies_list_seasons_in_order(self):
        self.assertEqual(trophies(profile()), [("Hart Memorial Trophy", ["2016–17", "2020–21"])])


class TestRenderPlayerPage(unittest.TestCase):
    def test_page_contents(self):
        page = render_player_page(profile(), "20 December 2026, 06:30 UTC")
        self.assertIn("<h1>Sam Example <span class=\"number\">#97</span></h1>", page)
        self.assertIn("<dd>Centre</dd>", page)
        self.assertIn("<dd>13 January 1997, Richmond Hill, ON, CAN</dd>", page)
        self.assertIn("<dd>2015 by EDM: round 1, 1st overall</dd>", page)
        self.assertIn('data-src="https://assets.nhle.com/mugs/nhl/20262027/EDM/1.png"', page)
        self.assertIn("<td>2015–16</td><td>Edmonton Oilers</td>", page)
        self.assertIn('<tr class="total"><td>Career</td>', page)
        self.assertIn("Hart Memorial Trophy ×2", page)
        self.assertEqual(page.count("<tr>"), 3)  # header row + 2 NHL seasons

    def test_no_trophies(self):
        page = render_player_page(profile(awards=[]), "today")
        self.assertIn("No NHL trophies yet.", page)

    def test_name_is_escaped(self):
        page = render_player_page(profile(firstName={"default": "<b>"}), "today")
        self.assertIn("&lt;b&gt; Example", page)
        self.assertNotIn("<b> Example", page)


if __name__ == "__main__":
    unittest.main()
