"""Full-season projections for NHL player stats."""

import math

SEASON_GAMES = 84


def project(stat, games_played, season_games=SEASON_GAMES):
    """Project a stat (goals, assists or points) across a full season.

    Example: 40 points in 20 games -> 40 / 20 = 2 -> 2 * 84 = 168.

    The result is rounded to the nearest whole number, with exact halves
    rounding up. A player with no games played projects to 0.
    """
    if games_played == 0:
        return 0

    projected = stat / games_played * season_games

    # Python's built-in round() sends halves to the nearest even number
    # (round(20.5) is 20), so add 0.5 and round down to get 21.
    return math.floor(projected + 0.5)
