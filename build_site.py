"""Build the website: fetch the latest stats and write site/index.html.

Run with: python3 build_site.py
"""

import html
from datetime import datetime, timezone
from pathlib import Path
from string import Template

from fetch_stats import (
    TOP_N,
    combine_players,
    fetch_player,
    fetch_team_codes,
    fetch_team_skaters,
    top_players,
)
from player_pages import render_player_page
from projection import SEASON_GAMES

PROJECT_DIR = Path(__file__).parent
TEMPLATE_FILE = PROJECT_DIR / "templates" / "index.html"
OUTPUT_FILE = PROJECT_DIR / "site" / "index.html"
PLAYERS_DIR = PROJECT_DIR / "site" / "players"


def player_link(player):
    """The address of a player's bio page, relative to the main page."""
    return f"players/{player['player_id']}.html"


def check_players(players):
    """Stop the build if the data looks broken, so the live site keeps yesterday's table.

    The NHL API is unofficial and could return an empty or half-filled answer.
    Raising an error fails the GitHub Actions build, which skips publishing.
    """
    if len(players) < TOP_N:
        raise ValueError(f"Expected {TOP_N} players but got {len(players)}: not publishing.")
    if sum(p["points"] for p in players) == 0:
        raise ValueError("Every player has 0 points: not publishing.")


def render_row(rank, player):
    """Turn one player record into a table row (<tr>) of HTML.

    rank is the row number shown in the first column (1 for the top row).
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
    name_cell = f'<td><a href="{player_link(player)}">{name}</a></td>'
    cells = [f'<td class="rank">{rank}</td>', name_cell, f"<td>{team}</td>"]
    cells += [f'<td class="num">{n}</td>' for n in numbers]
    cells += [f'<td class="num proj">{n}</td>' for n in projected]
    return "        <tr>" + "".join(cells) + "</tr>"


def render_page(players, updated):
    """Fill the HTML template with the players' rows and the update time."""
    template = Template(TEMPLATE_FILE.read_text(encoding="utf-8"))
    return template.substitute(
        rows="\n".join(render_row(rank, p) for rank, p in enumerate(players, start=1)),
        season_games=SEASON_GAMES,
        updated=html.escape(updated),
    )


def main():
    rows = []
    for team in fetch_team_codes():
        rows.extend(fetch_team_skaters(team))
    players = top_players(combine_players(rows))
    check_players(players)

    updated = datetime.now(timezone.utc).strftime("%d %B %Y, %H:%M UTC")
    OUTPUT_FILE.parent.mkdir(exist_ok=True)
    OUTPUT_FILE.write_text(render_page(players, updated), encoding="utf-8")
    print(f"Wrote {len(players)} players to {OUTPUT_FILE}")

    # One bio page per player: 100 more API calls.
    PLAYERS_DIR.mkdir(exist_ok=True)
    for player in players:
        profile = fetch_player(player["player_id"])
        page = render_player_page(profile, updated)
        (PLAYERS_DIR / f"{player['player_id']}.html").write_text(page, encoding="utf-8")
    print(f"Wrote {len(players)} player pages to {PLAYERS_DIR}")


if __name__ == "__main__":
    main()
