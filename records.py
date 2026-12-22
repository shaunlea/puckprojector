"""NHL single-season records, and the note shown when a player is on pace to beat one.

These are all-time regular-season records, for any player and for defencemen.
They're typed in by hand, so update the lists if one is ever broken.
"""

# (projected stat, what to call it, record, who holds it)
RECORDS = [
    ("p_goals", "goals", 92, "Wayne Gretzky, 1981–82"),
    ("p_assists", "assists", 163, "Wayne Gretzky, 1985–86"),
    ("p_points", "points", 215, "Wayne Gretzky, 1985–86"),
]

# The same stats, in the same order, for defencemen only.
DEFENCE_RECORDS = [
    ("p_goals", "goals", 48, "Paul Coffey, 1985–86"),
    ("p_assists", "assists", 102, "Bobby Orr, 1970–71"),
    ("p_points", "points", 139, "Bobby Orr, 1970–71"),
]


def record_note(player):
    """The note for a player on pace to set a record, or "" if they aren't.

    Only beating a record counts: a projection that equals it would tie it,
    not set a new one. A player can be on pace for more than one. If a
    defenceman is on pace to beat the overall record for a stat, the note
    gives that one and leaves out the smaller defenceman record.
    """
    notes = []
    for overall, defence in zip(RECORDS, DEFENCE_RECORDS):
        choices = [("NHL record", overall)]
        if player["position"] == "D":
            choices.append(("NHL record for a defenceman", defence))
        for title, (stat, label, record, holder) in choices:
            if player[stat] > record:
                notes.append(f"On pace for {player[stat]} {label} ({title}: {record}, {holder})")
                break  # the overall record is checked first, so stop there
    return "; ".join(notes)
