"""Build the website: fetch the latest stats and write site/index.html.

Run with: python3 build_site.py
"""

import html
from datetime import datetime, timezone
from pathlib import Path
from string import Template

from fetch_stats import combine_players, fetch_team_codes, fetch_team_skaters, top_players
from projection import SEASON_GAMES

PROJECT_DIR = Path(__file__).parent
TEMPLATE_FILE = PROJECT_DIR / "templates" / "index.html"
OUTPUT_FILE = PROJECT_DIR / "site" / "index.html"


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
    cells = [f'<td class="rank">{rank}</td>', f"<td>{name}</td>", f"<td>{team}</td>"]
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

    updated = datetime.now(timezone.utc).strftime("%d %B %Y, %H:%M GMT")
    OUTPUT_FILE.parent.mkdir(exist_ok=True)
    OUTPUT_FILE.write_text(render_page(players, updated), encoding="utf-8")
    print(f"Wrote {len(players)} players to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
