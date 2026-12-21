"""Form: how far each player has moved in the table since the previous day.

Each build publishes rankings.json next to the page. The next build downloads
it from the live site and compares. Nothing here uses the network, so it can
all be tested with made-up rankings.

rankings.json looks like this:

    {
      "date": "2026-12-21",
      "ranking": [8478402, 8477934, ...],
      "baseline": {"date": "2026-12-20", "ranking": [8477934, 8478402, ...]}
    }

"ranking" is today's top 100 player IDs in table order (row 1 first), as
of the latest build today. "baseline" is the previous day's ranking: the one
Form compares against. It's null until there is a previous day to compare
with.

The site builds several times a day (06:27, the 09:27 backup, and on every
push), but the stats only change overnight. Comparing with the previous
*build* would show no movement after the first build of the day, so every
build on the same day keeps the same baseline.
"""

# A move of at least this many places gets an arrow.
FORM_PLACES = 3


def next_rankings(today, ranking, previous):
    """The rankings.json data for this build.

    today: today's date as text, e.g. "2026-12-21".
    ranking: today's player IDs in table order.
    previous: the data from the live rankings.json, or None if there wasn't
    one (the first build ever) or it couldn't be read.
    """
    if not valid(previous):
        baseline = None
    elif previous["date"] == today:
        # Another build on the same day: keep comparing with the same day.
        baseline = previous.get("baseline")
    else:
        # The first build on a new day: the last ranking from the previous
        # day becomes what we compare with.
        baseline = {"date": previous["date"], "ranking": previous["ranking"]}
    if not valid(baseline):
        baseline = None
    return {"date": today, "ranking": list(ranking), "baseline": baseline}


def valid(data):
    """True if data looks like {"date": "...", "ranking": [...]}.

    The file comes from the live site, so check its shape rather than trust
    it: a broken file should mean an empty Form column, not a failed build.
    """
    return (
        isinstance(data, dict)
        and isinstance(data.get("date"), str)
        and isinstance(data.get("ranking"), list)
    )


def places_moved(player_id, rank, baseline):
    """How many places a player has moved up since the baseline.

    Positive is up (e.g. from 10th to 6th is 4), negative is down. None if
    there's no baseline, or the player wasn't in it (new to the top 100).
    """
    if baseline is None or player_id not in baseline["ranking"]:
        return None
    old_rank = baseline["ranking"].index(player_id) + 1
    return old_rank - rank


def form_arrow(moved):
    """'up', 'down' or '' (no arrow) for a number of places moved."""
    if moved is None:
        return ""
    if moved >= FORM_PLACES:
        return "up"
    if moved <= -FORM_PLACES:
        return "down"
    return ""
