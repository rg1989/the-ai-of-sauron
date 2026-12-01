"""The squares a zone's 3D sets stand on: which block the way, which hide what is behind them, and every square
under a set (no walk ends there).

A zone's `diorama.models` places sets (`content/kit/sets/<id>.json`): `{"set": id, "at": [x, z], "turn": degrees,
"scale": n}`. A set has `"size": [wide, deep]` in metres. It blocks every square under it unless it says
`"blocks": false` (a bed of vegetables, the sails of a mill), and hides what is behind it only when it says
`"hides": true` (a set taller than a hero's eyes). A square is under a set when its middle lies in the set's turned
footprint, widened by EDGE.

Ported from the old dm/rules/setpieces.py (itself a port of the board's footprint.js), so the rules and the picture
cannot disagree. A set whose file is missing blocks nothing here: game/content/check.py reports it.
"""

import json
import math
from dataclasses import dataclass
from pathlib import Path

METRE = 1.25  # squares in a metre of a model
EDGE = 0.1  # a square is under a piece when its middle is this near the footprint

Square = tuple[int, int]


@dataclass(frozen=True)
class Squares:
    blocked: frozenset  # under a set that blocks
    hides: frozenset  # under a set that hides
    under: frozenset  # under any set


def load_sets(folder) -> dict:
    """Every set file in a folder, by its id (the file name without .json)."""
    sets = {}
    for path in sorted(Path(folder).glob("*.json")):
        with open(path) as f:
            sets[path.stem] = json.load(f)
    return sets


def to_local(piece: dict, x: float, z: float) -> tuple[float, float]:
    """A point on the ground as the piece sees it: (across its front, deep toward its front)."""
    angle = math.radians(piece.get("turn") or 0)
    dx = x - piece["at"][0]
    dz = z - piece["at"][1]
    across = dx * math.cos(angle) - dz * math.sin(angle)
    along = dx * math.sin(angle) + dz * math.cos(angle)
    return across, along


def cells_under(piece: dict) -> list[Square]:
    """The squares whose middle lies under a piece {"at": [x, z], "size": [wide, deep] in squares, "turn"}, row by
    row."""
    wide, deep = piece["size"]
    reach = math.hypot(wide, deep) / 2 + 1
    cx, cz = piece["at"]
    cells = []
    for y in range(math.floor(cz - reach), math.floor(cz + reach) + 1):
        for x in range(math.floor(cx - reach), math.floor(cx + reach) + 1):
            across, along = to_local(piece, x + 0.5, y + 0.5)
            if abs(across) <= wide / 2 + EDGE and abs(along) <= deep / 2 + EDGE:
                cells.append((x, y))
    return cells


def footprint_of(entry: dict, set_spec: dict) -> dict:
    """A zone's entry for a set, as a piece in squares."""
    scale = METRE * (entry.get("scale") or 1)
    wide, deep = set_spec["size"]
    return {"at": entry["at"], "size": [wide * scale, deep * scale], "turn": entry.get("turn") or 0}


def blocks(set_spec: dict) -> bool:
    """The set stands in the way: every set does, unless it says "blocks": false."""
    return set_spec.get("blocks", True) is not False


def hides(set_spec: dict) -> bool:
    """The set hides what is behind it: only a set that says "hides": true."""
    return set_spec.get("hides") is True


def set_ids(diorama: dict) -> list[str]:
    """Every set a zone's 3D board uses (placed by hand, or as a tile's model), each once, in order."""
    out = []
    for entry in diorama.get("models") or []:
        _add(out, entry.get("set"))
    for choices in (diorama.get("tiles3d") or {}).values():
        for choice in choices if isinstance(choices, list) else []:
            _add(out, choice.get("set"))
    return out


def _add(out: list, set_id) -> None:
    if isinstance(set_id, str) and set_id and set_id not in out:
        out.append(set_id)


def squares_of(models: list, sets: dict, width: int, height: int) -> Squares:
    """The squares of a zone under its placed sets (`diorama.models`), cut to the map."""
    blocked, hiding, under = set(), set(), set()
    for entry in models or []:
        spec = sets.get(entry.get("set"))
        if not spec or "size" not in spec:
            continue
        cells = {(x, y) for x, y in cells_under(footprint_of(entry, spec)) if 0 <= x < width and 0 <= y < height}
        under |= cells
        if blocks(spec):
            blocked |= cells
        if hides(spec):
            hiding |= cells
    return Squares(frozenset(blocked), frozenset(hiding), frozenset(under))


# Light at night (owner, 2026-11-22). A set that glows (an iron lamp, candles, a crystal) lights the squares round it
# while the zone's lamps are lit; a lit square is seen from afar by a hero with a clear line to it (game/rules/
# sight.py), as a virtual tabletop treats light apart from a character's own sight.
LIGHT_REACH = 3  # squares a glowing set lights round its own square, unless the set says `light_reach`
PRESET_LAMPS = {"day": 0, "dusk": 0.7, "night": 1, "overcast": 0.15, "torch": 1}  # web/js/board/diorama/presets.js
LAMPS_ON = 0.5


def lamps_lit(diorama: dict) -> bool:
    """The zone's lamps burn: its lighting's `lamps`, else its preset's (a preset given by its name alone too)."""
    lighting = diorama.get("lighting") if isinstance(diorama, dict) else None
    if isinstance(lighting, str):
        return PRESET_LAMPS.get(lighting, 0) >= LAMPS_ON
    if not isinstance(lighting, dict):
        return False
    lamps = lighting.get("lamps", PRESET_LAMPS.get(lighting.get("preset", "day"), 0))
    return float(lamps or 0) >= LAMPS_ON


def lights_of(models: list, sets: dict) -> tuple:
    """((square, reach), ...): the placed sets that glow, each on the square it stands on."""
    out = []
    for entry in models or []:
        spec = sets.get(entry.get("set")) or {}
        if spec.get("glows") and "at" in entry:
            x, z = entry["at"]
            out.append(((int(x), int(z)), int(spec.get("light_reach", LIGHT_REACH))))
    return tuple(out)
