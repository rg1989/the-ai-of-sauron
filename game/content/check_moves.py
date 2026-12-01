"""A person's story moves (game/rules/story_moves.py): `"moves": [{"when": {"quest": "<id>"}, "zone": "<zone>",
"cell": "<cell>"}]`. Each rule is one quest of the act; the zone is a built zone of the act other than the person's
own; the cell is one a figure may stop on there (check_board.stand_problem) and no other person of the act is
placed on it.

    problems(content) -> list[str]
"""

from game.content.check_board import stand_problem
from game.content.model import Content
from game.rules.grid import cell_name

KEYS = {"when", "zone", "cell"}


def problems(content: Content) -> list[str]:
    out = []
    for person in content.act.people.values():
        for n, move in enumerate(person.moves, start=1):
            out += _move(content, person, n, move)
    return out


def _move(content: Content, person, n: int, move) -> list[str]:
    what = f"{person.id}: move {n}"
    if not isinstance(move, dict) or set(move) != KEYS:
        return [f"{what} is {{when, zone, cell}}, not {move!r}"]
    out = _when(content, what, move["when"])
    zone = content.zones.get(move["zone"])
    if move["zone"] not in {entry["zone"] for entry in content.act.zones} or zone is None:
        return out + [f"{what} goes to {move['zone']}, which is not built"]
    if move["zone"] == person.zone:
        return out + [f"{what} goes to {move['zone']}, where the act places them already"]
    stand = stand_problem(zone, move["cell"], f"{person.id} (move {n})")
    if stand:
        return out + stand
    return out + _taken(content, person, what, move)


def _when(content: Content, what: str, when) -> list[str]:
    if not isinstance(when, dict) or set(when) != {"quest"}:
        return [f'{what} when {when!r}: give {{"quest": "<quest id>"}}']
    if when["quest"] not in {q.get("id") for q in content.act.quests}:
        return [f"{what} when quest {when['quest']}: no quest of the act"]
    return []


def _taken(content: Content, person, what: str, move: dict) -> list[str]:
    for other in content.act.people.values():
        if other.id != person.id and other.zone == move["zone"] and other.cell == move["cell"]:
            return [f"{what} ends on {cell_name(move['cell'])} in {move['zone']}, where {other.id} stands"]
    return []
