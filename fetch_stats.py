"""Fetch NHL skater stats and print the top 100 with full-season projections.

Run with: python3 fetch_stats.py
"""

import json
import urllib.request

from projection import project

API_BASE = "https://api-web.nhle.com/v1"
TOP_N = 100


def get_json(url):
    """Download a URL and return its JSON body as Python data."""
    request = urllib.request.Request(url, headers={"User-Agent": "puckprojector"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch_team_codes():
    """Return the codes of every current NHL team, e.g. ['ANA', 'BOS', ...]."""
    standings = get_json(f"{API_BASE}/standings/now")["standings"]
    return sorted(team["teamAbbrev"]["default"] for team in standings)


def fetch_team_skaters(team):
    """Return one team's skaters for this regular season, each tagged with the team code."""
    skaters = get_json(f"{API_BASE}/club-stats/{team}/now")["skaters"]
    for skater in skaters:
        skater["team"] = team
    return skaters


def fetch_player(player_id):
    """Return one player's full NHL profile: bio, draft, career stats and trophies."""
    return get_json(f"{API_BASE}/player/{player_id}/landing")


def combine_players(rows):
    """Merge rows for the same player into one record per player.

    A player traded mid-season has a row for each team, each holding only
    the stats earned there, so their numbers are added together.
    """
    players = {}
    for row in rows:
        player_id = row["playerId"]
        if player_id not in players:
            players[player_id] = {
                "player_id": player_id,
                "name": f"{row['firstName']['default']} {row['lastName']['default']}",
                "position": row["positionCode"],  # C, L, R or D (defence)
                "teams": [],
                "games_played": 0,
                "goals": 0,
                "assists": 0,
                "points": 0,
            }
        player = players[player_id]
        player["teams"].append(row["team"])
        player["games_played"] += row["gamesPlayed"]
        player["goals"] += row["goals"]
        player["assists"] += row["assists"]
        player["points"] += row["points"]
    return list(players.values())


def add_projections(player):
    """Add projected goals, assists and points to a player record.

    Projected points are projected goals plus projected assists, so the
    three projected columns always add up on the page.
    """
    games = player["games_played"]
    player["p_goals"] = project(player["goals"], games)
    player["p_assists"] = project(player["assists"], games)
    player["p_points"] = player["p_goals"] + player["p_assists"]
    return player


def top_players(players, count=TOP_N):
    """Pick the top players by current points, then order them by projected points."""
    leaders = sorted(players, key=lambda p: p["points"], reverse=True)[:count]
    for player in leaders:
        add_projections(player)
    return sorted(leaders, key=lambda p: (p["p_points"], p["points"]), reverse=True)


def print_table(players):
    """Print the players as a plain text table in the terminal."""
    header = f"{'#':>3}  {'Player':<26}{'Team':<9}{'GP':>4}{'G':>4}{'A':>4}{'P':>4}   {'pG':>4}{'pA':>4}{'pP':>4}"
    print(header)
    print("-" * len(header))
    for rank, p in enumerate(players, start=1):
        team = "/".join(p["teams"])
        print(
            f"{rank:>3}  {p['name']:<26}{team:<9}"
            f"{p['games_played']:>4}{p['goals']:>4}{p['assists']:>4}{p['points']:>4}   "
            f"{p['p_goals']:>4}{p['p_assists']:>4}{p['p_points']:>4}"
        )


def main():
    rows = []
    for team in fetch_team_codes():
        rows.extend(fetch_team_skaters(team))
    players = combine_players(rows)
    print_table(top_players(players))


if __name__ == "__main__":
    main()
