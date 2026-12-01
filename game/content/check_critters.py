"""The critters' part of the content check (docs/decisions.md section 7): every kind a zone lists is in
content/catalog/critters.json, every catalogue model is a file with the clips it names (rule 2: a missing model is
an error at load, never a stand-in), its moves are ones the board plays, and each zone has ground for its kinds.

    problems(content, art_root) -> list[str]
"""

from pathlib import Path

from game.content import critters, glb
from game.content.model import Content

MOVES = ("hop", "scurry")  # what web/js/board/critters/ plays
MOST = 30  # critters of one kind in a zone


def problems(content: Content, art_root) -> list[str]:
    kinds = critters.catalogue(content)
    out = []
    for kind, entry in kinds.items():
        out += _entry(kind, entry, Path(art_root))
    for zone_id in content.zones:
        out += _zone(content, zone_id, kinds)
    return out


def _entry(kind: str, entry: dict, art_root: Path) -> list[str]:
    out = []
    if entry.get("moves") not in MOVES:
        out.append(f"critter {kind}: moves must be one of {', '.join(MOVES)} (not {entry.get('moves')})")
    size = entry.get("size")
    if not isinstance(size, int | float) or not 0 < size < 2:
        out.append(f"critter {kind}: size must be a number of squares above 0 and below 2")
    if not entry.get("on"):
        out.append(f"critter {kind}: on must name at least one ground tile")
    return out + _file(kind, entry, art_root)


def _file(kind: str, entry: dict, art_root: Path) -> list[str]:
    file = entry.get("file", "")
    path = art_root / file
    if not file or not path.is_file():
        return [f"critter {kind}: file {file} is missing"]
    try:
        doc = glb.model_json(path)
    except (ValueError, OSError) as bad:
        return [f"critter {kind}: {file}: {bad}"]
    names = {animation.get("name") for animation in doc.get("animations", [])}
    return [
        f"critter {kind}: clip {clip} is not in {file}" for clip in entry.get("clips", {}).values() if clip not in names
    ]


def _zone(content: Content, zone_id: str, kinds: dict) -> list[str]:
    out = []
    zone = content.zones[zone_id]
    for kind, count in critters.in_zone(content, zone_id).items():
        if kind not in kinds:
            out.append(f"zone {zone_id}: critter {kind} is not in content/catalog/critters.json")
            continue
        if not isinstance(count, int) or isinstance(count, bool) or not 1 <= count <= MOST:
            out.append(f"zone {zone_id}: critter {kind} count must be a whole number from 1 to {MOST}")
        if not critters.ground_of(zone, kinds[kind]):
            out.append(f"zone {zone_id}: no square of {_ground_words(kinds[kind])} for critter {kind}")
    return out


def _ground_words(entry: dict) -> str:
    words = " or ".join(entry.get("on", []))
    near = entry.get("near")
    return f"{words} beside {' or '.join(near)}" if near else words
