"""The kit a built zone uses: its sets (and their part models), its tile models and its painted pieces.

    problems(content, art_root) -> list[str]
    model_problem(what, model, art_root) -> list[str]     a kit model "<pack>/<file>" under art/kit/models/

Pieces are the painted cards and wall, roof, door and window pictures of content/kit/index.json (files under
art/kit/): those a zone's recipes name, and those its diorama lists by name ("tree-*" means at least one piece
whose name starts with "tree-"; "none" leaves a square bare).
"""

import json
from pathlib import Path

from game.content import glb
from game.content.model import Content, Zone
from game.content.setpieces import load_sets, set_ids

RECIPE_PIECES = (
    ("walls", "piece"),
    ("roof", "piece"),
    ("roof", "gable"),
    ("door",),
    ("window",),
    ("sign",),
    ("under",),
)


def model_problem(what: str, model: str, art_root: Path) -> list[str]:
    """[] when a kit model (named "<pack>/<file>") is a model file under art/kit/models/, else its problem."""
    path = art_root / "art" / "kit" / "models" / model
    if not path.is_file():
        return [f"{what}: model {model} is missing (art/kit/models/{model})"]
    try:
        glb.model_json(path)
    except (ValueError, OSError) as bad:
        return [f"{what}: model {model}: {bad}"]
    return []


def problems(content: Content, art_root: Path) -> list[str]:
    """Every set a built zone uses exists and its part models exist; so do its tile models and its pieces."""
    root = Path(content.root) / "kit"
    sets = load_sets(root / "sets")
    index = _read(root / "index.json").get("pieces", {})
    out, seen = [], set()
    for zone in content.zones.values():
        for set_id in set_ids(zone.diorama):
            if set_id not in sets:
                out.append(f"zone {zone.id}: set {set_id} has no file (content/kit/sets/{set_id}.json)")
            elif set_id not in seen:
                seen.add(set_id)
                out += _set_parts(set_id, sets[set_id], art_root, index)
        out += _tile_models(zone, art_root)
        out += piece_problems(zone, root, art_root)
    return out


SHAPES = ("box", "ring", "cylinder", "cone", "disc", "plane")


def _set_parts(set_id: str, spec: dict, art_root: Path, index: dict) -> list[str]:
    out = [] if "size" in spec else [f"set {set_id}: no size"]
    for part in spec.get("parts", []):
        if "shape" in part:  # made by the board (web/js/board/diorama/prims.js), painted with kit paintings
            if part["shape"] not in SHAPES:
                out.append(f"set {set_id}: no shape {part['shape']!r} (one of {', '.join(SHAPES)})")
        else:
            out += model_problem(f"set {set_id}", part.get("model", ""), art_root)
        out += _paint_problems(set_id, part, index)
    return out


def _paint_problems(set_id: str, part: dict, index: dict) -> list[str]:
    """A part may be painted with kit paintings (set-melt.js): each one must be a piece with a file."""
    names = [part.get("paint"), part.get("picture"), *(part.get("paints") or {}).values()]
    return [
        f"set {set_id}: painting {name} is not a kit piece"
        for name in names
        if name and not index.get(name, {}).get("file")
    ]


def _tile_models(zone, art_root: Path) -> list[str]:
    out = []
    for tile, choices in (zone.diorama.get("tiles3d") or {}).items():
        what = f"zone {zone.id}: tile {tile}"
        if isinstance(choices, dict):
            run = choices.get("run", {})
            models = [run.get("model", "")] + [top.get("model", "") for top in run.get("top", [])]
        else:
            models = [choice["model"] for choice in choices if "model" in choice]
        for model in dict.fromkeys(models):
            out += model_problem(what, model, art_root)
    return out


def piece_problems(zone: Zone, kit_root: Path, art_root: Path) -> list[str]:
    """Every recipe the zone builds with exists, and every piece it or the zone names is a painted piece with a
    file."""
    index = _read(kit_root / "index.json").get("pieces", {})
    out, names = [], []
    for recipe_id in recipes_of(zone.diorama):
        recipe = _read(kit_root / "recipes" / f"{recipe_id}.json")
        if not recipe:
            out.append(f"zone {zone.id}: recipe {recipe_id} has no file (content/kit/recipes/{recipe_id}.json)")
        names += pieces_of_recipe(recipe)
    names += pieces_of_diorama(zone.diorama)
    for name in dict.fromkeys(names):
        out += _piece_problem(zone.id, name, index, art_root)
    return out


def _read(path: Path) -> dict:
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def recipes_of(diorama: dict) -> list[str]:
    ids = [diorama.get("recipe")] + [b.get("recipe") for b in diorama.get("buildings", [])]
    ids += [(diorama.get(key) or {}).get("recipe") for key in ("rock", "drop")]
    return [recipe for recipe in dict.fromkeys(ids) if recipe]


def pieces_of_recipe(recipe: dict) -> list[str]:
    names = []
    for path in RECIPE_PIECES:
        value = recipe
        for key in path:
            value = value.get(key) if isinstance(value, dict) else None
        if isinstance(value, str):
            names.append(value)
    return names


def pieces_of_diorama(diorama: dict) -> list[str]:
    """The pieces a zone's diorama names: per-tile lists, areas, single squares, sprinkles, trim and placed cards."""
    names = []
    lists = list((diorama.get("props") or {}).values()) + list((diorama.get("trim") or {}).values())
    for area in diorama.get("areas") or []:
        lists += list((area.get("props") or {}).values())
    lists += [sprinkle.get("pieces", []) for sprinkle in diorama.get("sprinkle") or []]
    for pieces in lists:
        names += pieces
    names += list((diorama.get("at") or {}).values())
    names += [item.get("piece") for item in diorama.get("items") or [] if item.get("piece")]
    return [name for name in names if name != "none"]


def _piece_problem(zone_id: str, name: str, index: dict, art_root: Path) -> list[str]:
    if name.endswith("*"):
        if not any(key.startswith(name[:-1]) for key in index):
            return [f"zone {zone_id}: no kit piece matches {name}"]
        return []
    if name not in index:
        return [f"zone {zone_id}: piece {name} is not in content/kit/index.json"]
    if not (art_root / "art" / "kit" / index[name]["file"]).is_file():
        return [f"zone {zone_id}: piece {name}: art/kit/{index[name]['file']} is missing"]
    return []
