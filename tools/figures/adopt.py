"""`adopt <world> <id...>`: the entry "<world>/<id>" of content/catalog/figures.json (docs/contracts.md 1.4), read
from the shrunk file itself: its clips are the roles the file has (Tripo's slash is the attack: the board's
clips.js and game/content/glb.py), its bones are read from the file (a missing one fails plainly). `front` is 270
for a new entry; a front set by eye, a `hide`, `emotes` and a written `looks` are never overwritten. A new entry's
`looks` is a placeholder, so `plan` shows it until a person has looked at the model from three sides. Free.

A variant of the sheet (variants.py) gets its entry with no file work: `of` its model's entry, its own size, tall and
tint, and the placeholder looks until a person writes them.

    run_adopt(deps, world, ids) -> exit code
"""

import json
from functools import partial

from game.content.glb import node_names, roles
from tools.figures import casting, variants
from tools.figures.catalog_text import put
from tools.figures.glb import read_json
from tools.figures.stop import Stop
from tools.figures.variants import PLACEHOLDER

FRONT = 270  # the pilot (the lord) faced south at rest with 270, as the old Tripo figures did
ROLE_ORDER = ("idle", "walk", "attack", "hit", "fall")
BONES = {
    "biped": {
        "right": "mixamorig:RightHand",
        "left": "mixamorig:LeftHand",
        "head": "mixamorig:Head",
        "back": "mixamorig:Spine2",
    },
    # the old project's Tripo quadrupeds (creatures/giant-badger): no hands
    "quadruped": {"head": "tripo::Head_1", "back": "tripo::Spine_2"},
}


def run_adopt(deps, world: str, ids: list[str]) -> int:
    sheet = casting.load(deps.roots, world)
    figure_ids, named = variants.split(sheet, ids)
    figures = casting.pick(sheet, figure_ids)
    code = 0
    for figure in figures:
        code = max(code, _write(deps, world, figure.id, partial(_figure_entry, deps.roots, world, figure)))
    for variant in named:  # after the figures: a variant's model may be adopted in the same command
        code = max(code, _write(deps, world, variant.id, partial(variants.entry_of, world, variant)))
    return code


def _figure_entry(roots, world: str, figure, old: dict, _book: dict) -> dict:
    return entry_of(roots, world, figure, old)


def _write(deps, world: str, fid: str, make) -> int:
    """Write the entry `make(its old entry, the whole catalogue)` gives; 1 when it stops."""
    path = deps.roots.catalog()
    text = path.read_text()
    key = f"{world}/{fid}"
    book = json.loads(text)
    try:
        entry = make(book.get(key, {}), book)
    except Stop as stop:
        deps.say(str(stop))
        return 1
    path.write_text(put(text, key, entry))
    deps.say(f"  {key}: {_said(entry)}, looks: {entry['looks'][:60]}")
    return 0


def _said(entry: dict) -> str:
    if "of" in entry:
        own = ", ".join(f"{k} {entry[k]}" for k in ("size", "tall", "tint") if k in entry)
        return f"a variant of {entry['of']}" + (f" ({own})" if own else "")
    return f"clips {entry['clips']}, bones {list(entry['bones'])}"


def entry_of(roots, world: str, figure, old: dict) -> dict:
    path = roots.shrunk(world, figure.id)
    if not path.exists():
        raise Stop(f"{figure.id}: no shrunk file ({path}): run shrink {world} {figure.id} first.")
    doc = read_json(path)
    have = roles(doc)
    nodes = node_names(doc)
    bones = BONES[figure.rig]
    missing = [bone for bone in bones.values() if bone not in nodes]
    if missing:
        raise Stop(f"{figure.id}: {path.name} has no bone {', '.join(missing)}. The entry was not written.")
    entry = {
        "file": roots.entry_file(world, figure.id),
        "front": old.get("front", FRONT),
        "size": figure.size,
        "tall": figure.tall,
        "moves": "walk",
        "clips": [role for role in ROLE_ORDER if role in have],
        "bones": dict(bones),
    }
    for kept, value in old.items():
        if kept not in entry and kept != "looks":
            entry[kept] = value
    entry["looks"] = old.get("looks") or PLACEHOLDER
    return entry
