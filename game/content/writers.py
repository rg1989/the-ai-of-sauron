"""The writers of `python -m game.content new item|person|zone` (game/content/__main__.py): a valid starting entry.

    new_item(content_dir, id)                          catalog/items.json
    new_person(content_dir, id, world=None, act=None)  the act's people, on a free square of its start zone
    new_zone(content_dir, id, world=None, act=None)    the world's zones/<id>.json and its entry in the act
    act_path(content_dir, world=None, act=None)        the act file a writer writes into

`world` defaults to the world whose acts name `act`, else the first world; `act` to that world's first act. An id
that exists is refused with a ValueError that says so (a zone id over all worlds: the kit index names a zone's
ground by its id). The first zone an act gets is its start zone.
"""

import json
from pathlib import Path

from game.content.load import load, world_of
from game.rules.grid import cell_name


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def title(new_id: str) -> str:
    return new_id.replace("-", " ").replace("_", " ")


def act_path(content_dir: Path, world: str | None = None, act: str | None = None) -> Path:
    world = world or world_of(content_dir, act)
    world_dir = content_dir / "worlds" / world
    if not (world_dir / "world.json").is_file():
        raise ValueError(f"There is no world {world}.")
    acts = read(world_dir / "world.json").get("acts") or []
    act = act or (acts[0] if acts else "")
    if act not in acts:
        raise ValueError(
            f"The world {world} has no act {act or '(none)'}: make one with `new act <id> --world {world}`."
        )
    return world_dir / "acts" / f"{act}.json"


def new_item(content_dir: Path, new_id: str, world: str | None = None, act: str | None = None) -> Path:
    path = content_dir / "catalog" / "items.json"
    items = read(path)
    if new_id in items:
        raise ValueError(f"There is an item {new_id} already.")
    skins = read(content_dir / "catalog" / "skins.json")
    skin = next((key for key, skin in skins.items() if "model" in skin), next(iter(skins), ""))
    name = title(new_id)
    items[new_id] = {"name": name, "words": [name], "slot": "hand", "use": "trinket", "skin": skin, "stats": {}}
    write(path, items)
    return path


def new_person(content_dir: Path, new_id: str, world: str | None = None, act: str | None = None) -> Path:
    path = act_path(content_dir, world, act)
    data = read(path)
    if any(p["id"] == new_id for p in data["people"]):
        raise ValueError(f"There is a person {new_id} already.")
    start = next((z["zone"] for z in data["zones"] if z.get("start")), data["zones"][0]["zone"])
    entry = {
        "id": new_id,
        "name": title(new_id).title(),
        "kind": "person",
        "model": "",
        "zone": start,
        "cell": _free_cell(content_dir, path, start),
        "side": "neutral",
        "voice": "",
        "stats": {"hp": 4, "ac": 10, "speed": 6, "init": 0, "attacks": []},
        "persona": "",
        "holds": {},
        "wears": {},
    }
    data["people"].append(entry)
    write(path, data)
    return path


def _free_cell(content_dir: Path, path: Path, zone_id: str) -> str:
    """A walkable square of the zone near its first hero spawn that nobody takes (the content loader's names)."""
    content = load(content_dir, path.parent.parent.name, path.stem)
    zone = content.zones[zone_id]
    taken = {p.cell for p in content.act.people.values() if p.zone == zone_id}
    x0, y0 = zone.spawns[0] if zone.spawns else (1, 1)
    ring = sorted(
        ((x, y) for y in range(zone.height) for x in range(zone.width)),
        key=lambda c: abs(c[0] - x0) + abs(c[1] - y0),
    )
    stops = set(zone.exits) | set(zone.under_sets) | set(zone.spawns)
    for cell in ring:
        if zone.walkable(cell) and cell not in taken and cell not in stops and zone.tile(cell) != "door":
            return cell_name(cell)
    return "A1"


ZONE_ROWS = ["#" * 12] + ["#" + "." * 10 + "#" for _ in range(8)] + ["#" * 12]


def new_zone(content_dir: Path, new_id: str, world: str | None = None, act: str | None = None) -> Path:
    path_of_act = act_path(content_dir, world, act)
    data = read(path_of_act)
    if any(z["zone"] == new_id for z in data["zones"]) or list((content_dir / "worlds").glob(f"*/zones/{new_id}.json")):
        raise ValueError(f"There is a zone {new_id} already.")
    path = path_of_act.parent.parent / "zones" / f"{new_id}.json"
    zone = {
        "id": new_id,
        "name": title(new_id).title(),
        "place": "town",
        "width": 12,
        "height": 10,
        "light": 6,
        "about": "",
        "places": [],
        "rows": ZONE_ROWS,
        "legend": {"#": "wall", ".": "floor-stone"},
        "doors": {},
        "exits": {},
        "objects": {},
        "spawns": {"hero": [[2, 2], [3, 2], [2, 3], [3, 3]]},
        "diorama": {"lighting": "day"},
    }
    write(path, zone)
    entry = {"zone": new_id, "opens": "start"}
    if not any(z.get("start") for z in data["zones"]):
        entry["start"] = True  # an act's first zone is where its story starts
    data["zones"].append(entry)
    write(path_of_act, data)
    return path


WRITERS = {"item": new_item, "person": new_person, "zone": new_zone}
