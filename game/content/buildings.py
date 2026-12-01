"""The buildings of a zone, read from its squares as the board reads them (web/js/board/diorama/buildings.js).

A shell square is a wall, door or window tile. A building the zone names (diorama.buildings: {id, recipe, box: [x, y,
width, height], room?: [[x, y, width, height]]}) takes the shell squares inside its box; its room is the squares of
the box no walk from outside reaches (4 ways, never through a shell square) plus its named room. Every other patch
of shell squares that touch (8 ways) is a building of its own, built by the zone's recipe. A building is roofed when
its recipe has a roof (content/kit/recipes/<id>.json): a yard, a cellar or a palisade has none, so who stands in it is
seen from outside.

    load_roofs(folder) -> {recipe id: roofed}
    buildings_of(zone, roofs) -> (Building, ...)
"""

import json
from dataclasses import dataclass
from pathlib import Path

Cell = tuple[int, int]
SHELL = frozenset({"wall", "door", "window"})
SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))
AROUND = tuple((dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)


@dataclass(frozen=True)
class Building:
    id: str
    name: str  # "Inkwell Tower"
    cells: frozenset  # its shell and its room
    roofed: bool


def load_roofs(folder) -> dict[str, bool]:
    roofs = {}
    for path in sorted(Path(folder).glob("*.json")):
        data = json.loads(path.read_text())
        roofs[data.get("id", path.stem)] = bool(data.get("roof"))
    return roofs


def _shell(zone, cell: Cell) -> bool:
    return zone.on_map(cell) and zone.tile(cell) in SHELL


def _enclosed(zone, box) -> set[Cell]:
    """The squares of a box that no walk from the ring round it reaches."""
    bx, by, bw, bh = box
    x0, y0, x1, y1 = bx - 1, by - 1, bx + bw, by + bh
    ring = [(x, y) for x in range(x0, x1 + 1) for y in (y0, y1)] + [(x, y) for y in range(y0, y1 + 1) for x in (x0, x1)]
    reached = {c for c in ring if not _shell(zone, c)}
    todo = list(reached)
    while todo:
        x, y = todo.pop()
        for dx, dy in SIDES:
            nxt = (x + dx, y + dy)
            inside = x0 <= nxt[0] <= x1 and y0 <= nxt[1] <= y1
            if inside and nxt not in reached and not _shell(zone, nxt):
                reached.add(nxt)
                todo.append(nxt)
    box_cells = {(x, y) for x in range(bx, bx + bw) for y in range(by, by + bh)}
    return {c for c in box_cells if not _shell(zone, c) and c not in reached}


def _named(zone, entry: dict, taken: set, roofs: dict) -> Building | None:
    bx, by, bw, bh = entry["box"]
    shell = {(x, y) for x in range(bx, bx + bw) for y in range(by, by + bh) if _shell(zone, (x, y))} - taken
    taken |= shell
    room = _enclosed(zone, entry["box"])
    for rx, ry, rw, rh in entry.get("room", []):
        room |= {(x, y) for x in range(rx, rx + rw) for y in range(ry, ry + rh) if not _shell(zone, (x, y))}
    if not shell and not room:
        return None
    name = entry.get("name") or entry["id"].replace("-", " ").title()
    return Building(entry["id"], name, frozenset(shell | room), roofs.get(entry.get("recipe"), False))


def _patch(zone, start: Cell, taken: set) -> set[Cell]:
    cells, todo = {start}, [start]
    taken.add(start)
    while todo:
        x, y = todo.pop()
        for dx, dy in AROUND:
            nxt = (x + dx, y + dy)
            if _shell(zone, nxt) and nxt not in taken:
                taken.add(nxt)
                cells.add(nxt)
                todo.append(nxt)
    return cells


def _auto(zone, shell: set, roofed: bool) -> Building:
    xs, ys = [c[0] for c in shell], [c[1] for c in shell]
    box = (min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)
    room = _enclosed(zone, box)
    return Building(f"auto-{box[0]}-{box[1]}", "a building", frozenset(shell | room), roofed)


def buildings_of(zone, roofs: dict[str, bool]) -> tuple[Building, ...]:
    taken: set[Cell] = set()
    found = [b for entry in zone.diorama.get("buildings", []) if (b := _named(zone, entry, taken, roofs))]
    roofed = roofs.get(zone.diorama.get("recipe"), False)
    for y in range(zone.height):
        for x in range(zone.width):
            if _shell(zone, (x, y)) and (x, y) not in taken:
                found.append(_auto(zone, _patch(zone, (x, y), taken), roofed))
    return tuple(found)
