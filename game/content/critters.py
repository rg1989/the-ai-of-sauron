"""Critters (docs/decisions.md section 7, docs/contracts.md 1.3 and 1.3b): the catalogue and what a zone lists.

    catalogue(content) -> dict          content/catalog/critters.json ({} when the world has none)
    in_zone(content, zone_id) -> dict   the zone file's `critters` {kind: count} ({} when it lists none)
    ground_of(zone, entry) -> set[Cell] the squares a kind lives on: its `on` tiles, outside every building box,
                                        beside one of its `near` tiles when it names them

Critters are drawn and moved by each screen (web/js/board/critters/), never in the state. The zone's key is read
from its file here because the zone dataclass (game/content/model.py) does not carry it.
"""

import json
from pathlib import Path

from game.content.model import Content, Zone

Cell = tuple[int, int]
AROUND = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dx, dy) != (0, 0)]


def catalogue(content: Content) -> dict:
    path = Path(content.root) / "catalog" / "critters.json"
    return json.loads(path.read_text()) if path.is_file() else {}


def in_zone(content: Content, zone_id: str) -> dict:
    path = Path(content.root) / "worlds" / content.world.get("id", "") / "zones" / f"{zone_id}.json"
    if not path.is_file():
        return {}
    return dict(json.loads(path.read_text()).get("critters", {}))


def ground_of(zone: Zone, entry: dict) -> set[Cell]:
    on, near = set(entry.get("on", [])), set(entry.get("near", []))
    boxes = [b["box"] for b in zone.diorama.get("buildings", []) if "box" in b]
    found = set()
    for y in range(zone.height):
        for x in range(zone.width):
            if zone.tile((x, y)) in on and not _in_a_box(boxes, x, y) and (not near or _beside(zone, x, y, near)):
                found.add((x, y))
    return found


def _in_a_box(boxes: list, x: int, y: int) -> bool:
    return any(bx <= x < bx + bw and by <= y < by + bh for bx, by, bw, bh in boxes)


def _beside(zone: Zone, x: int, y: int, near: set) -> bool:
    return any(zone.on_map((x + dx, y + dy)) and zone.tile((x + dx, y + dy)) in near for dx, dy in AROUND)
