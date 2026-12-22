import unittest

from player_pages import (
    DEFAULT_COLOURS,
    TEAM_COLOURS,
    birthplace,
    current_season,
    jersey_colours,
    milestone_projections,
    draft_text,
    nhl_seasons,
    ordinal,
    render_player_page,
    season_label,
    size_text,
    trophies,
)


# A fake record from the main table, shaped like top_players() output.
PLAYER = {
    "games_played": 20, "goals": 10, "assists": 30, "points": 40,
    "p_goals": 42, "p_assists": 126, "p_points": 168,
}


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
        "playerId": 8478402,
        "firstName": {"default": "Sam"},
        "lastName": {"default": "Example"},
        "sweaterNumber": 97,
        "position": "C",
        "shootsCatches": "L",
        "currentTeamAbbrev": "EDM",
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


class TestMilestoneProjections(unittest.TestCase):
    def test_milestones(self):
        # 100 goals and 150 assists in 400 games: 0.25 and 0.375 per game.
        total = {"gamesPlayed": 400, "goals": 100, "assists": 150, "points": 250}
        self.assertEqual(milestone_projections(total), [
            (1000, 250, 375, 625),
            (1250, 313, 469, 782),   # 312.5 and 468.75 round up
            (1500, 375, 563, 938),   # 562.5 rounds up
            (1750, 438, 656, 1094),  # 437.5 rounds up
        ])

    def test_points_are_goals_plus_assists(self):
        # 1 goal and 1 assist in 8 games, to 1,000 games: 125 + 125.
        total = {"gamesPlayed": 8, "goals": 1, "assists": 1, "points": 2}
        self.assertEqual(milestone_projections(total)[0], (1000, 125, 125, 250))

    def test_milestones_already_passed_are_skipped(self):
        total = {"gamesPlayed": 1250, "goals": 500, "assists": 700, "points": 1200}
        self.assertEqual([p[0] for p in milestone_projections(total)], [1500, 1750])

    def test_no_games(self):
        self.assertEqual(milestone_projections({"gamesPlayed": 0, "goals": 0, "assists": 0, "points": 0}), [])


class TestJerseyColours(unittest.TestCase):
    def test_every_nhl_team_has_colours(self):
        self.assertEqual(len(TEAM_COLOURS), 32)

    def test_colours_are_hex_codes(self):
        for team, colours in TEAM_COLOURS.items():
            self.assertEqual(len(colours), 3, team)
            for colour in colours:
                self.assertRegex(colour, r"^#[0-9A-F]{6}$", team)

    def test_known_team(self):
        self.assertEqual(jersey_colours("EDM"), ("#041E42", "#FF4C00", "#FF4C00"))

    def test_unknown_team_gets_default(self):
        self.assertEqual(jersey_colours("XYZ"), DEFAULT_COLOURS)
        self.assertEqual(jersey_colours(None), DEFAULT_COLOURS)


class TestRenderPlayerPage(unittest.TestCase):
    def test_page_contents(self):
        page = render_player_page(profile(), PLAYER, "20 December 2026, 06:30 UTC")
        self.assertIn("<h1>Sam Example</h1>", page)
        self.assertIn('aria-label="Pixel-art jersey: Sam Example, number 97"', page)
        self.assertIn("<dd>Centre</dd>", page)
        self.assertIn("<dd>13 January 1997, Richmond Hill, ON, CAN</dd>", page)
        self.assertIn("<dd>2015 by EDM: round 1, 1st overall</dd>", page)
        self.assertIn('data-surname="Example" data-number="97"', page)
        self.assertIn('data-body="#041E42" data-trim="#FF4C00" data-letters="#FF4C00"', page)
        self.assertIn("<td>2015–16</td><td>Edmonton Oilers</td>", page)
        self.assertIn('<tr class="total"><td>Career</td>', page)
        self.assertIn("Hart Memorial Trophy ×2", page)
        # Career: 40 games, 8 goals, 140 assists.
        self.assertIn('<tr class="pace"><td>1,000 games</td><td>Projected</td>'
                      '<td class="num">1000</td><td class="num">200</td><td class="num">3500</td>'
                      '<td class="num">3700</td>', page)
        self.assertEqual(page.count('class="pace"'), 5)  # 4 milestones + this season
        self.assertNotIn("Per game", page)
        self.assertNotIn("PIM", page)
        self.assertNotIn("+/-", page)
        self.assertEqual(page.count("<tr>"), 5)  # 2 header rows, this season so far, 2 NHL seasons

    def test_this_season_is_above_career(self):
        page = render_player_page(profile(), PLAYER, "today")
        self.assertIn('<tr><td>2016–17</td><td class="num">20</td><td class="num">10</td>'
                      '<td class="num">30</td><td class="num">40</td></tr>', page)
        self.assertIn('<tr class="pace"><td>Projected</td><td class="num">84</td><td class="num">42</td>'
                      '<td class="num">126</td><td class="num">168</td></tr>', page)
        self.assertLess(page.index("<h2>This Season</h2>"), page.index("<h2>NHL Career"))

    def test_last_five_games_row_is_above_the_season(self):
        games = [{"goals": 1, "assists": 2, "points": 3}] * 5
        page = render_player_page(profile(last5Games=games), PLAYER, "today")
        self.assertIn('<tr><td>Last 5 Games</td><td class="num">5</td><td class="num">5</td>'
                      '<td class="num">10</td><td class="num">15</td></tr>\n'
                      '        <tr><td>2016–17</td>', page)

    def test_last_five_games_row_needs_five_games_this_season(self):
        games = [{"goals": 1, "assists": 2, "points": 3}] * 5
        page = render_player_page(profile(last5Games=games), dict(PLAYER, games_played=4), "today")
        self.assertNotIn("<td>Last 5 Games</td>", page)

    def test_current_season_without_nhl_seasons(self):
        self.assertEqual(current_season(profile(seasonTotals=[])), "So far")

    def test_no_trophies(self):
        page = render_player_page(profile(awards=[]), PLAYER, "today")
        self.assertIn("No NHL trophies yet.", page)

    def test_name_is_escaped(self):
        page = render_player_page(profile(firstName={"default": "<b>"}), PLAYER, "today")
        self.assertIn("&lt;b&gt; Example", page)
        self.assertNotIn("<b> Example", page)


if __name__ == "__main__":
    unittest.main()
