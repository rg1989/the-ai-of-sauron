"""The LOCKED DOORS part of the turn prompt (package G1, rule 2): only in an act where a door opens by an act
(game/rules/doors.py changeable), the doors of the party's zone with a story lock that stand shut, each with who
keeps it and its key, so the DM knows what `unlock` may open:

    LOCKED DOORS (unlock opens one only as its line says):
    - the church door (AH10): kept by Father Emeric (emeric); key: none

    parts(game, content) -> [str]    [] where no door opens by an act, or none stands locked here
"""

from game.content.model import Content, Door
from game.rules import doors
from game.rules.grid import cell_name
from game.state.model import Game

HEAD = "LOCKED DOORS (unlock opens one only as its line says):"


def parts(game: Game, content: Content) -> list[str]:
    zone = content.zones.get(game.zone)
    if zone is None or not doors.changeable(content):
        return []
    shut = [d for d in zone.doors if d.opens and not doors.unlocked(game, zone.id, d) and not _open(game, d)]
    if not shut:
        return []
    return ["\n".join([HEAD, *(_line(content, door) for door in shut)])]


def _open(game: Game, door: Door) -> bool:
    return any(cell in game.doors_open for cell in door.cells)


def _line(content: Content, door: Door) -> str:
    people = content.act.people
    keepers = ", ".join(f"{people[fid].name} ({fid})" for fid in door.kept_by if fid in people) or "nobody"
    return f"- {door.name} ({cell_name(door.cells[0])}): kept by {keepers}; key: {door.key or 'none'}"
