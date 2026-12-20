import unittest

from player_pages import (
    FACIAL_HAIR_STYLES,
    TEMPLATE_FILE,
    birthplace,
    facial_hair,
    milestone_projections,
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
        "playerId": 8478402,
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


class TestFacialHair(unittest.TestCase):
    def test_same_player_always_gets_the_same_look(self):
        self.assertEqual(facial_hair(8478402), facial_hair(8478402))

    def test_picks_a_known_style(self):
        for player_id in range(8470000, 8470050):
            self.assertIn(facial_hair(player_id), FACIAL_HAIR_STYLES)

    def test_every_style_has_a_shape_in_the_template(self):
        # The shapes are drawn by the script in templates/player.html.
        template = TEMPLATE_FILE.read_text(encoding="utf-8")
        for style in FACIAL_HAIR_STYLES:
            self.assertIn(f'"{style}": [', template)

    def test_every_style_gets_used(self):
        styles = {facial_hair(player_id) for player_id in range(8470000, 8470100)}
        self.assertEqual(styles, set(FACIAL_HAIR_STYLES))


class TestRenderPlayerPage(unittest.TestCase):
    def test_page_contents(self):
        page = render_player_page(profile(), "20 December 2026, 06:30 UTC")
        self.assertIn("<h1>Sam Example <span class=\"number\">#97</span></h1>", page)
        self.assertIn("<dd>Centre</dd>", page)
        self.assertIn("<dd>13 January 1997, Richmond Hill, ON, CAN</dd>", page)
        self.assertIn("<dd>2015 by EDM: round 1, 1st overall</dd>", page)
        self.assertIn('data-src="https://assets.nhle.com/mugs/nhl/20262027/EDM/1.png"', page)
        self.assertIn(f'data-beard="{facial_hair(8478402)}"', page)
        self.assertIn("drawShape(context, CHRISTMAS_HAT);", page)
        self.assertIn("<td>2015–16</td><td>Edmonton Oilers</td>", page)
        self.assertIn('<tr class="total"><td>Career</td>', page)
        self.assertIn("Hart Memorial Trophy ×2", page)
        # Career: 40 games, 8 goals, 140 assists.
        self.assertIn('<tr class="pace"><td>1,000 games</td><td>Projected</td>'
                      '<td class="num">1000</td><td class="num">200</td><td class="num">3500</td>'
                      '<td class="num">3700</td>', page)
        self.assertEqual(page.count('class="pace"'), 4)
        self.assertNotIn("Per game", page)
        self.assertNotIn("PIM", page)
        self.assertNotIn("+/-", page)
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
