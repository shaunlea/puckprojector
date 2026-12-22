"""Streak: a pixel-art fire for a player on a hot run, or an icicle for a cold one.

Based on points in the player's last 5 games, which come from their NHL
profile (last5Games). Nothing here uses the network, so it can all be tested
with made-up games.
"""

STREAK_GAMES = 5
HOT_POINTS = 7   # this many or more: fire
COLD_POINTS = 2  # this many or fewer: icicle

# The icons, drawn as 10 x 10 pixels. Each letter is a colour in COLOURS and
# "." is see-through. Edit the letters to change the drawings.
ICONS = {
    "fire": [
        "....R.....",
        "....RR....",
        "...RRR..R.",
        ".R.ROORRR.",
        ".RRROORRR.",
        "RRROOOORRR",
        "RROOYYOORR",
        "RROYYYYORR",
        ".ROYYYYOR.",
        "..RRYYRR..",
    ],
    "icicle": [
        "WWWWWWWWWW",
        "LLLLLLLLLL",
        "WLBWLLBWLB",
        "WLBWLLBWLB",
        "WB.WLLB.WB",
        "WB.WLLB.WB",
        "B...WLB..B",
        "....WB....",
        "....WB....",
        "....B.....",
    ],
}
COLOURS = {
    "R": "#ff3b1f",  # red
    "O": "#ff9a1f",  # orange
    "Y": "#ffe34d",  # yellow
    "W": "#ffffff",  # white
    "L": "#9fe0ff",  # light blue
    "B": "#3f9fe8",  # blue
}


def last_games(profile, games_played):
    """The player's last 5 games, or [] if they haven't played 5 this season.

    Without that check, the last 5 games early in October would include
    some from last season.
    """
    games = profile.get("last5Games", [])
    if games_played < STREAK_GAMES or len(games) < STREAK_GAMES:
        return []
    return games


def recent_points(profile, games_played):
    """Points in the player's last 5 games, or None if they haven't played 5 this season."""
    games = last_games(profile, games_played)
    if not games:
        return None
    return sum(game["points"] for game in games)


def streak_icon(points):
    """'fire', 'icicle' or '' (no icon) for a number of points in the last 5 games."""
    if points is None:
        return ""
    if points >= HOT_POINTS:
        return "fire"
    if points <= COLD_POINTS:
        return "icicle"
    return ""


def render_streak_cell(points):
    """The Streak table cell. data-value lets the heading sort by recent points."""
    icon = streak_icon(points)
    value = points or 0
    if not icon:
        return f'<td class="streak" data-value="{value}"></td>'
    unit = "point" if points == 1 else "points"
    label = f"{points} {unit} in the last {STREAK_GAMES} games"
    # <title> shows the label when the mouse is over the icon.
    return (
        f'<td class="streak" data-value="{value}"><svg role="img" aria-label="{label}">'
        f'<title>{label}</title><use href="#{icon}"/></svg></td>'
    )


def render_icons():
    """Both drawings as SVG symbols, put in the page once and reused by every row."""
    symbols = []
    for name, grid in ICONS.items():
        pixels = "".join(
            f'<rect x="{x}" y="{y}" width="1" height="1" fill="{COLOURS[letter]}"/>'
            for y, line in enumerate(grid)
            for x, letter in enumerate(line)
            if letter != "."
        )
        symbols.append(f'<symbol id="{name}" viewBox="0 0 10 10">{pixels}</symbol>')
    return "".join(symbols)
