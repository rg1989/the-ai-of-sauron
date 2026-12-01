"""A person the act spares (package G1, rule 1; game/rules/spared.py): `"spared": "<one sentence>"`, the words a
player reads when a blow is refused, and a side that never fights (friend or neutral). A spared foe would start
fights by its watch that it can never join.

    problems(content) -> list[str]
"""

from game.content.model import Content

SIDES = ("friend", "neutral")


def problems(content: Content) -> list[str]:
    out = []
    for person in content.act.people.values():
        if person.spared == "":
            continue
        if not isinstance(person.spared, str) or not person.spared.strip():
            out.append(
                f"{person.id}: spared is one sentence a player reads when a blow is refused, not {person.spared!r}"
            )
        elif person.side not in SIDES:
            out.append(f"{person.id}: a spared person is a friend or neutral (they never fight), not {person.side}")
    return out
