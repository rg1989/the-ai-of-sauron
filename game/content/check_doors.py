"""The doors of the act's built zones (package G1, rule 2; game/rules/doors.py): a story lock's key is an item of
the catalogue, every keeper (`kept_by`) a person of the act, and a story lock has a key or a keeper (else nothing
opens it). A lock of another shape cannot load (game/content/zones.py).

    problems(content) -> list[str]
"""

from game.content.model import Content, Door
from game.rules.grid import cell_name


def problems(content: Content) -> list[str]:
    out = []
    for zone in content.zones.values():
        for door in zone.doors:
            out += [f"zone {zone.id}: {door.name} ({cell_name(door.cells[0])}): {p}" for p in _door(content, door)]
    return out


def _door(content: Content, door: Door) -> list[str]:
    out = [f"kept_by {fid} is no person of the act" for fid in door.kept_by if fid not in content.act.people]
    if door.key is not None and door.key not in content.items:
        out.append(f"key {door.key} is no item of the catalogue")
    if door.opens and door.key is None and not door.kept_by:
        out.append("a story lock with no key and no keeper: nothing opens it (give it a key or kept_by)")
    return out
