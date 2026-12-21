"""Build the website: fetch the latest stats and write site/index.html,
a page per player (e.g. site/connormcdavid.html), and site/rankings.json (for Form).

Run with: python3 build_site.py
"""

import html
import json
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from string import Template
from zoneinfo import ZoneInfo

from fetch_stats import (
    TOP_N,
    combine_players,
    fetch_player,
    fetch_team_codes,
    fetch_team_skaters,
    get_json,
    top_players,
)
from form import form_arrow, next_rankings, places_moved
from player_pages import render_player_page
from projection import SEASON_GAMES

PROJECT_DIR = Path(__file__).parent
TEMPLATE_FILE = PROJECT_DIR / "templates" / "index.html"
OUTPUT_FILE = PROJECT_DIR / "site" / "index.html"
RANKINGS_FILE = PROJECT_DIR / "site" / "rankings.json"

# The live copy of rankings.json, published by the previous build.
LIVE_RANKINGS_URL = "https://puckprojector.com/rankings.json"


# Letters that don't split into a plain letter plus an accent.
SPECIAL_LETTERS = str.maketrans({"ø": "o", "ł": "l", "đ": "d", "ð": "d", "æ": "ae", "œ": "oe", "þ": "th"})


def name_slug(name):
    """A name as it appears in a web address: 'Tim Stützle' -> 'timstutzle'."""
    # NFD splits accented letters in two (ü -> u + ¨); then keep only a-z and 0-9.
    letters = unicodedata.normalize("NFD", name.casefold().translate(SPECIAL_LETTERS))
    return "".join(c for c in letters if c.isascii() and c.isalnum())


def add_slugs(players):
    """Give each player a unique "slug": the web address of their bio page.

    If two players share a name, the one with the lowest player ID gets the
    plain address and the others have their ID added, e.g.
    eliaspettersson-8483678. Going by ID rather than table position means
    the two don't swap addresses when they pass each other in the table.
    """
    used = set()
    for player in sorted(players, key=lambda p: p["player_id"]):
        slug = name_slug(player["name"])
        if not slug:
            slug = str(player["player_id"])
        elif slug in used:
            slug = f"{slug}-{player['player_id']}"
        used.add(slug)
        player["slug"] = slug


def check_players(players):
    """Stop the build if the data looks broken, so the live site keeps yesterday's table.

    The NHL API is unofficial and could return an empty or half-filled answer.
    Raising an error fails the GitHub Actions build, which skips publishing.
    """
    if len(players) < TOP_N:
        raise ValueError(f"Expected {TOP_N} players but got {len(players)}: not publishing.")
    if sum(p["points"] for p in players) == 0:
        raise ValueError("Every player has 0 points: not publishing.")


def render_form_cell(moved):
    """The Form cell: a green up arrow, a red down arrow, or empty.

    moved is the number of places moved up since the previous day (negative
    for down), or None for a player new to the top 100. data-value holds the
    number, so clicking the Form heading sorts by how far players moved.
    """
    arrow = form_arrow(moved)
    value = moved or 0
    if arrow == "up":
        label = f"Up {moved} places since yesterday"
        symbol = "&#9650;"  # ▲
    elif arrow == "down":
        label = f"Down {-moved} places since yesterday"
        symbol = "&#9660;"  # ▼
    else:
        return f'<td class="form" data-value="{value}"></td>'
    return (
        f'<td class="form" data-value="{value}">'
        f'<span class="{arrow}" role="img" aria-label="{label}" title="{label}">{symbol}</span></td>'
    )


def render_row(rank, player, moved=None):
    """Turn one player record into a table row (<tr>) of HTML.

    rank is the row number shown in the first column (1 for the top row).
    moved is the number of places moved since the previous day (see form.py).
    """
    # html.escape stops characters like < or & in a name from breaking the page.
    name = html.escape(player["name"])
    team = html.escape("/".join(sorted(player["teams"])))
    numbers = [
        player["games_played"],
        player["goals"],
        player["assists"],
        player["points"],
    ]
    projected = [
        SEASON_GAMES,
        player["p_goals"],
        player["p_assists"],
        player["p_points"],
    ]
    name_cell = f'<td><a href="{player['slug']}">{name}</a></td>'
    cells = [f'<td class="rank">{rank}</td>', name_cell, render_form_cell(moved), f"<td>{team}</td>"]
    cells += [f'<td class="num">{n}</td>' for n in numbers]
    cells += [f'<td class="num proj">{n}</td>' for n in projected]
    return "        <tr>" + "".join(cells) + "</tr>"


def render_page(players, updated, baseline=None):
    """Fill the HTML template with the players' rows and the update time.

    baseline is the previous day's ranking, for the Form column (see form.py).
    """
    template = Template(TEMPLATE_FILE.read_text(encoding="utf-8"))
    rows = [
        render_row(rank, p, places_moved(p["player_id"], rank, baseline))
        for rank, p in enumerate(players, start=1)
    ]
    return template.substitute(
        rows="\n".join(rows),
        season_games=SEASON_GAMES,
        updated=html.escape(updated),
    )


def fetch_live_rankings():
    """Download the rankings.json the previous build published, or None.

    If the live site can't be reached or the file is missing (as on the very
    first build), the Form column is left empty rather than failing the build.
    """
    try:
        return get_json(LIVE_RANKINGS_URL)
    except (OSError, ValueError) as error:  # network errors and bad JSON
        print(f"No previous rankings ({error}): Form column will be empty.")
        return None


def main():
    rows = []
    for team in fetch_team_codes():
        rows.extend(fetch_team_skaters(team))
    players = top_players(combine_players(rows))
    check_players(players)
    add_slugs(players)

    updated = datetime.now(timezone.utc).strftime("%d %B %Y, %H:%M UTC")
    # A "day" for Form is a UK day, as the site's daily build is at 06:27 UK time.
    today = datetime.now(ZoneInfo("Europe/London")).date().isoformat()
    rankings = next_rankings(today, [p["player_id"] for p in players], fetch_live_rankings())

    OUTPUT_FILE.parent.mkdir(exist_ok=True)
    OUTPUT_FILE.write_text(render_page(players, updated, rankings["baseline"]), encoding="utf-8")
    print(f"Wrote {len(players)} players to {OUTPUT_FILE}")
    RANKINGS_FILE.write_text(json.dumps(rankings), encoding="utf-8")
    baseline_date = rankings["baseline"]["date"] if rankings["baseline"] else "nothing"
    print(f"Wrote {RANKINGS_FILE} (Form compares with {baseline_date})")

    # One bio page per player: 100 more API calls.
    # GitHub Pages serves connormcdavid.html at puckprojector.com/connormcdavid.
    for player in players:
        profile = fetch_player(player["player_id"])
        page = render_player_page(profile, updated)
        (OUTPUT_FILE.parent / f"{player['slug']}.html").write_text(page, encoding="utf-8")
    print(f"Wrote {len(players)} player pages to {OUTPUT_FILE.parent}")


if __name__ == "__main__":
    main()
