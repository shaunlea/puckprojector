"""Turn a player's NHL profile into a bio page.

The profile comes from the API's /v1/player/{id}/landing endpoint (see
fetch_stats.fetch_player). Nothing here uses the network, so every function
can be tested with a hand-made profile.
"""

import html
from datetime import date
from pathlib import Path
from string import Template

from projection import SEASON_GAMES, project
from streak import last_games

TEMPLATE_FILE = Path(__file__).parent / "templates" / "player.html"

POSITIONS = {
    "C": "Centre",
    "L": "Left wing",
    "R": "Right wing",
    "D": "Defence",
    "G": "Goaltender",
}

# Career lengths to project to. The NHL record is 1,779 games (Patrick
# Marleau), so 2,000 would be beyond anyone who has ever played.
MILESTONES = (1000, 1250, 1500, 1750)

# Colours for the pixel-art jersey on each player's page, roughly matching
# each team's home jersey: (body, trim, letters). The trim is the collar and
# the stripes on the sleeves and hem; the letters are the surname and number.
TEAM_COLOURS = {
    "ANA": ("#FC4C02", "#000000", "#FFFFFF"),
    "BOS": ("#000000", "#FFB81C", "#FFB81C"),
    "BUF": ("#003087", "#FFB81C", "#FFFFFF"),
    "CAR": ("#CE1126", "#000000", "#FFFFFF"),
    "CBJ": ("#002654", "#CE1126", "#FFFFFF"),
    "CGY": ("#C8102E", "#F1BE48", "#FFFFFF"),
    "CHI": ("#CF0A2C", "#000000", "#FFFFFF"),
    "COL": ("#6F263D", "#236192", "#FFFFFF"),
    "DAL": ("#006847", "#FFFFFF", "#FFFFFF"),
    "DET": ("#CE1126", "#FFFFFF", "#FFFFFF"),
    "EDM": ("#041E42", "#FF4C00", "#FF4C00"),
    "FLA": ("#C8102E", "#041E42", "#FFFFFF"),
    "LAK": ("#111111", "#A2AAAD", "#FFFFFF"),
    "MIN": ("#154734", "#A6192E", "#DDCBA4"),
    "MTL": ("#AF1E2D", "#192168", "#FFFFFF"),
    "NJD": ("#CE1126", "#000000", "#FFFFFF"),
    "NSH": ("#FFB81C", "#041E42", "#041E42"),
    "NYI": ("#00539B", "#F47D30", "#FFFFFF"),
    "NYR": ("#0038A8", "#CE1126", "#FFFFFF"),
    "OTT": ("#C52032", "#000000", "#FFFFFF"),
    "PHI": ("#F74902", "#000000", "#FFFFFF"),
    "PIT": ("#000000", "#FCB514", "#FCB514"),
    "SEA": ("#001628", "#99D9D9", "#FFFFFF"),
    "SJS": ("#006D75", "#000000", "#FFFFFF"),
    "STL": ("#002F87", "#FCB514", "#FFFFFF"),
    "TBL": ("#002868", "#FFFFFF", "#FFFFFF"),
    "TOR": ("#00205B", "#FFFFFF", "#FFFFFF"),
    "UTA": ("#010101", "#6CACE4", "#FFFFFF"),
    "VAN": ("#00205B", "#00843D", "#FFFFFF"),
    "VGK": ("#333F48", "#B4975A", "#FFFFFF"),
    "WPG": ("#041E42", "#AC162C", "#FFFFFF"),
    "WSH": ("#C8102E", "#041E42", "#FFFFFF"),
}

# For a team missing from the list above (e.g. a new team): grey and white.
DEFAULT_COLOURS = ("#555555", "#FFFFFF", "#FFFFFF")

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def ordinal(n):
    """1 -> '1st', 2 -> '2nd', 11 -> '11th', 23 -> '23rd'."""
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def season_label(season_id):
    """20152016 -> '2015–16'."""
    start = season_id // 10000
    return f"{start}–{str(start + 1)[-2:]}"


def format_date(iso_date):
    """'1997-01-13' -> '13 January 1997'."""
    d = date.fromisoformat(iso_date)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def draft_text(profile):
    """Describe the player's draft, e.g. '2015 by EDM: round 1, 1st overall'."""
    draft = profile.get("draftDetails")
    if not draft:
        return "Undrafted"
    return (
        f"{draft['year']} by {draft['teamAbbrev']}: "
        f"round {draft['round']}, {ordinal(draft['overallPick'])} overall"
    )


def birthplace(profile):
    """'Richmond Hill, ON, CAN', leaving out any part the API doesn't give."""
    parts = [
        profile.get("birthCity", {}).get("default"),
        profile.get("birthStateProvince", {}).get("default"),
        profile.get("birthCountry"),
    ]
    return ", ".join(p for p in parts if p)


def size_text(profile):
    """'185 cm, 88 kg (6 ft 1 in, 194 lb)'."""
    inches = profile["heightInInches"]
    return (
        f"{profile['heightInCentimeters']} cm, {profile['weightInKilograms']} kg "
        f"({inches // 12} ft {inches % 12} in, {profile['weightInPounds']} lb)"
    )


def nhl_seasons(profile):
    """Regular-season NHL rows only, oldest first.

    seasonTotals also holds junior leagues, other leagues and playoffs.
    A player traded mid-season has one row per team for that season.
    """
    rows = [
        s for s in profile.get("seasonTotals", [])
        if s.get("leagueAbbrev") == "NHL" and s.get("gameTypeId") == 2
    ]
    return sorted(rows, key=lambda s: (s["season"], s.get("sequence", 0)))


def trophies(profile):
    """Each trophy as (name, list of season labels), e.g. ('Hart Memorial Trophy', ['2016–17'])."""
    result = []
    for award in profile.get("awards", []):
        seasons = sorted(season_label(s["seasonId"]) for s in award.get("seasons", []))
        result.append((award["trophy"]["default"], seasons))
    return result


def stats_cells(stats):
    """The numbers for one row of the career table, in column order."""
    keys = ["gamesPlayed", "goals", "assists", "points"]
    return "".join(f'<td class="num">{stats.get(k, 0)}</td>' for k in keys)


def milestone_projections(total):
    """Projected career totals at each milestone the player hasn't reached yet.

    Returns a list of (games, goals, assists, points). Projected points are
    projected goals plus projected assists, as on the main page. A player
    with no games gets an empty list.
    """
    games = total.get("gamesPlayed", 0)
    if games == 0:
        return []
    projections = []
    for milestone in MILESTONES:
        if milestone <= games:
            continue  # already played that many: real totals beat a projection
        goals = project(total["goals"], games, milestone)
        assists = project(total["assists"], games, milestone)
        projections.append((milestone, goals, assists, goals + assists))
    return projections


def render_milestone_rows(total):
    """Rows for the bottom of the career table, one per milestone."""
    rows = []
    for games, goals, assists, points in milestone_projections(total):
        numbers = "".join(f'<td class="num">{n}</td>' for n in (games, goals, assists, points))
        rows.append(f'        <tr class="pace"><td>{games:,} games</td><td>Projected</td>{numbers}</tr>')
    return rows


def render_career_table(profile):
    """Season-by-season NHL regular-season rows, a career total row, then
    projections to career milestones."""
    rows = []
    for s in nhl_seasons(profile):
        team = html.escape(s["teamName"]["default"])
        rows.append(
            f"        <tr><td>{season_label(s['season'])}</td><td>{team}</td>"
            f"{stats_cells(s)}</tr>"
        )
    total = profile.get("careerTotals", {}).get("regularSeason")
    if total:
        rows.append(
            f'        <tr class="total"><td>Career</td><td></td>{stats_cells(total)}</tr>'
        )
        rows += render_milestone_rows(total)
    return "\n".join(rows)


def current_season(profile):
    """This season's label, e.g. '2026–27', or 'So far' if the profile has no NHL seasons."""
    seasons = nhl_seasons(profile)
    if not seasons:
        return "So far"
    return season_label(seasons[-1]["season"])


def render_season_rows(profile, player):
    """Rows for this season: the last 5 games, the stats so far, then the projection.

    The last 5 games row is left out until the player has 5 games this season.

    player is the record behind the player's row in the main table (see
    fetch_stats.top_players), so both pages always show the same numbers.
    """
    so_far = (player["games_played"], player["goals"], player["assists"], player["points"])
    projected = (SEASON_GAMES, player["p_goals"], player["p_assists"], player["p_points"])

    def cells(numbers):
        return "".join(f'<td class="num">{n}</td>' for n in numbers)

    rows = ""
    games = last_games(profile, player["games_played"])
    if games:
        recent = [len(games)] + [sum(g[stat] for g in games) for stat in ("goals", "assists", "points")]
        rows = f"        <tr><td>Last {len(games)} Games</td>{cells(recent)}</tr>\n"
    return rows + (
        f"        <tr><td>{current_season(profile)}</td>{cells(so_far)}</tr>\n"
        f'        <tr class="pace"><td>Projected</td>{cells(projected)}</tr>'
    )


def render_trophies(profile):
    """A list of trophies won, or a short note if there are none."""
    won = trophies(profile)
    if not won:
        return '<p class="none">No NHL trophies yet.</p>'
    items = []
    for name, seasons in won:
        count = f" ×{len(seasons)}" if len(seasons) > 1 else ""
        items.append(
            f"    <li><strong>{html.escape(name)}{count}</strong>"
            f' <span class="seasons">{", ".join(seasons)}</span></li>'
        )
    return "<ul>\n" + "\n".join(items) + "\n  </ul>"


def jersey_colours(team):
    """(body, trim, letters) for a team code such as 'EDM'."""
    return TEAM_COLOURS.get(team, DEFAULT_COLOURS)


def render_player_page(profile, player, updated):
    """Fill the player template with one player's profile and this season's stats.

    player is their record from the main table (see render_season_rows).
    """
    name = f"{profile['firstName']['default']} {profile['lastName']['default']}"
    number = profile.get("sweaterNumber")
    facts = [
        ("Team", profile.get("fullTeamName", {}).get("default", "")),
        ("Position", POSITIONS.get(profile.get("position"), profile.get("position", ""))),
        ("Shoots", {"L": "Left", "R": "Right"}.get(profile.get("shootsCatches"), "")),
        ("Born", f"{format_date(profile['birthDate'])}, {birthplace(profile)}"),
        ("Size", size_text(profile)),
        ("Draft", draft_text(profile)),
    ]
    facts_html = "\n".join(
        f"    <dt>{label}</dt><dd>{html.escape(value)}</dd>" for label, value in facts if value
    )
    body, trim, letters = jersey_colours(profile.get("currentTeamAbbrev"))
    template = Template(TEMPLATE_FILE.read_text(encoding="utf-8"))
    return template.substitute(
        name=html.escape(name),
        number=f", number {number}" if number else "",
        surname=html.escape(profile["lastName"]["default"]),
        sweater=number or "",
        body=body,
        trim=trim,
        letters=letters,
        facts=facts_html,
        season_rows=render_season_rows(profile, player),
        career_rows=render_career_table(profile),
        trophies=render_trophies(profile),
        updated=html.escape(updated),
    )
