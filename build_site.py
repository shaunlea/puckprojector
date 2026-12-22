"""Build the website: fetch the latest stats and write site/index.html
and a page per player (e.g. site/connormcdavid.html).

Run with: python3 build_site.py
"""

import html
import unicodedata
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
from records import record_note
from streak import recent_points, render_icons, render_streak_cell

PROJECT_DIR = Path(__file__).parent
TEMPLATE_FILE = PROJECT_DIR / "templates" / "index.html"
OUTPUT_FILE = PROJECT_DIR / "site" / "index.html"

# How the API's position codes are shown in the table. C and D stay as they are.
POSITION_LABELS = {"L": "LW", "R": "RW"}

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


def render_row(rank, player, note=None):
    """Turn one player record into a table row (<tr>) of HTML.

    rank is the row number shown in the first column (1 for the top row).
    note is the record note shown to the right of the table: "" gives an empty
    cell, and None leaves the cell out (when no player has a note).
    """
    # html.escape stops characters like < or & in a name from breaking the page.
    name = html.escape(player["name"])
    team = html.escape("/".join(sorted(player["teams"])))
    position = html.escape(POSITION_LABELS.get(player["position"], player["position"]))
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
    cells = [f'<td class="rank">{rank}</td>', name_cell, f"<td>{team}</td>", f"<td>{position}</td>"]
    cells += [f'<td class="num">{n}</td>' for n in numbers]
    cells += [f'<td class="num proj">{n}</td>' for n in projected]
    cells.append(render_streak_cell(player["recent_points"]))
    if note is not None:
        cells.append(f'<td class="record">{html.escape(note)}</td>')
    return "        <tr>" + "".join(cells) + "</tr>"


def render_page(players, updated):
    """Fill the HTML template with the players' rows and the update time."""
    template = Template(TEMPLATE_FILE.read_text(encoding="utf-8"))
    # The notes column is only added when at least one player is on record pace.
    notes = [record_note(p) for p in players]
    has_notes = any(notes)
    rows = [
        render_row(rank, p, note if has_notes else None)
        for rank, (p, note) in enumerate(zip(players, notes), start=1)
    ]
    return template.substitute(
        rows="\n".join(rows),
        sheet_class="sheet has-records" if has_notes else "sheet",
        record_heading='\n          <th class="record" aria-label="Record pace"></th>' if has_notes else "",
        icons=render_icons(),
        season_games=SEASON_GAMES,
        updated=html.escape(updated),
    )


def main():
    rows = []
    for team in fetch_team_codes():
        rows.extend(fetch_team_skaters(team))
    players = top_players(combine_players(rows))
    check_players(players)
    add_slugs(players)

    updated = datetime.now(timezone.utc).strftime("%d %B %Y, %H:%M UTC")
    # One profile per player: 100 more API calls. They're fetched before the
    # main page is written because its Streak column needs them too.
    profiles = {p["player_id"]: fetch_player(p["player_id"]) for p in players}
    for player in players:
        player["recent_points"] = recent_points(profiles[player["player_id"]], player["games_played"])

    OUTPUT_FILE.parent.mkdir(exist_ok=True)
    OUTPUT_FILE.write_text(render_page(players, updated), encoding="utf-8")
    print(f"Wrote {len(players)} players to {OUTPUT_FILE}")

    # One bio page per player.
    # GitHub Pages serves connormcdavid.html at puckprojector.com/connormcdavid.
    for player in players:
        page = render_player_page(profiles[player["player_id"]], player, updated)
        (OUTPUT_FILE.parent / f"{player['slug']}.html").write_text(page, encoding="utf-8")
    print(f"Wrote {len(players)} player pages to {OUTPUT_FILE.parent}")


if __name__ == "__main__":
    main()
