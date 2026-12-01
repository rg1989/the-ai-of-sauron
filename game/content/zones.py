"""One zone file (content/worlds/<world>/zones/<zone>.json) into a Zone (docs/contracts.md section 1.3).

Cell names ("J26") become squares ((9, 25)). Door squares that touch on a side are one door. The squares under the
zone's 3D sets come from game/content/setpieces.py, its buildings from game/content/buildings.py.
"""

from dataclasses import replace

from game.content.buildings import buildings_of
from game.content.model import Door, Exit, Zone
from game.content.setpieces import lamps_lit, lights_of, squares_of
from game.rules.grid import parse_cell

Cell = tuple[int, int]


def build_zone(data: dict, sets: dict, roofs: dict | None = None) -> Zone:
    """A Zone from its file's data, the kit's sets (id -> set) and which kit recipes have a roof (id -> bool)."""
    models = data.get("diorama", {}).get("models", [])
    squares = squares_of(models, sets, data["width"], data["height"])
    zone = Zone(
        id=data["id"],
        name=data["name"],
        width=data["width"],
        height=data["height"],
        rows=tuple(data["rows"]),
        legend=dict(data["legend"]),
        exits={parse_cell(name): build_exit(name, exit_data) for name, exit_data in data.get("exits", {}).items()},
        objects={parse_cell(name): dict(entry) for name, entry in data.get("objects", {}).items()},
        spawns=tuple(tuple(square) for square in data.get("spawns", {}).get("hero", [])),
        diorama=data.get("diorama", {}),
        blocked=squares.blocked,
        hides=squares.hides,
        under_sets=squares.under,
        light=data.get("light", 6),
        lights=lights_of(models, sets) if lamps_lit(data.get("diorama", {})) else (),
        about=data.get("about", ""),
        long_rest=bool(data.get("long_rest", False)),
        music=data.get("music") or {},  # checked by game/content/check_music.py
        ambience=data.get("ambience") or "",
        places=tuple(build_place(place) for place in data.get("places", [])),
    )
    doors = tuple(build_door(zone, name, entry) for name, entry in data.get("doors", {}).items())
    return replace(zone, doors=doors, buildings=buildings_of(zone, roofs or {}))


def build_exit(name: str, data: dict) -> Exit:
    arrive = parse_cell(data["arrive"]) if data.get("arrive") else None
    return Exit(cell=parse_cell(name), label=data["to"], zone=data["zone"], arrive=arrive, closed=data.get("closed"))


def build_place(data: dict) -> dict:
    return {**data, "at": parse_cell(data["at"])}


def build_door(zone: Zone, name: str, data: dict) -> Door:
    """A door named by its first square: that square and every door square that touches it on a side. Its `lock`
    is a DC (today's lock: shut, nothing in play opens it) or a story lock {"key": "<item id>" | null}; its
    `kept_by` lists the people who keep it (game/rules/doors.py)."""
    lock = data.get("lock", 0)
    kept_by = tuple(data.get("kept_by", []))
    cells = door_cells(zone, parse_cell(name))
    if isinstance(lock, dict):
        return Door(cells=cells, name=data["name"], opens=True, key=lock.get("key"), kept_by=kept_by)
    if isinstance(lock, bool) or not isinstance(lock, int):
        raise ValueError(f'door {name}: lock is a DC or {{"key": <item id>}}, not {lock!r}')
    return Door(cells=cells, name=data["name"], lock=lock, kept_by=kept_by)


def door_cells(zone: Zone, first: Cell) -> tuple[Cell, ...]:
    """The door squares joined to `first` on their sides, row by row."""
    found, todo = {first}, [first]
    while todo:
        x, y = todo.pop()
        for step in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if step not in found and zone.on_map(step) and zone.tile(step) == "door":
                found.add(step)
                todo.append(step)
    return tuple(sorted(found, key=lambda square: (square[1], square[0])))
