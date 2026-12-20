"""Turn a player's NHL profile into a bio page.

The profile comes from the API's /v1/player/{id}/landing endpoint (see
fetch_stats.fetch_player). Nothing here uses the network, so every function
can be tested with a hand-made profile.
"""

import html
from datetime import date
from pathlib import Path
from string import Template

TEMPLATE_FILE = Path(__file__).parent / "templates" / "player.html"

POSITIONS = {
    "C": "Centre",
    "L": "Left wing",
    "R": "Right wing",
    "D": "Defence",
    "G": "Goaltender",
}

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
    keys = ["gamesPlayed", "goals", "assists", "points", "plusMinus", "pim"]
    return "".join(f'<td class="num">{stats.get(k, 0)}</td>' for k in keys)


def render_career_table(profile):
    """Season-by-season NHL regular-season rows, then a career total row."""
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
    return "\n".join(rows)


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


def render_player_page(profile, updated):
    """Fill the player template with one player's profile."""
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
    template = Template(TEMPLATE_FILE.read_text(encoding="utf-8"))
    return template.substitute(
        name=html.escape(name),
        number=f"#{number}" if number else "",
        headshot=html.escape(profile.get("headshot", "")),
        facts=facts_html,
        career_rows=render_career_table(profile),
        trophies=render_trophies(profile),
        updated=html.escape(updated),
    )
