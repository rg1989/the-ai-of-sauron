"""The tints a zone builds with (docs/notes/last-look.md piece 1): each is a colour "#rrggbb" that multiplies a piece's
own colours on the board. A recipe (content/kit/recipes/<id>.json) may tint its walls (`walls.tint`), its roof
(`roof.tint`), its painted gables (`roof.gableTint`), its doors (`doorTint`) and its windows with their shutters
(`windowTint`); a zone's `diorama.tiles3d` a choice, a run or a thing on a run (`tint`); its `diorama.models` entry
the whole set it places (`tint`). A set's part (content/kit/sets/<id>.json) may say `tint` (in place of its model's
colour) and `lampLight`, a number 0 to 1: how much of the lamps' light out of doors it takes (a lamp post's iron by
its own lantern). Left out, the piece is as it was.

    problems(content) -> list[str]
    recipe_problems(recipe_id, recipe) -> list[str]
    zone_problems(zone) -> list[str]
    set_problems(set_id, data) -> list[str]
"""

import json
import re
from pathlib import Path

from game.content.check_kit import recipes_of
from game.content.model import Content, Zone

COLOUR = re.compile(r"#[0-9a-fA-F]{6}")
RECIPE_TINTS = (("walls", "tint"), ("roof", "tint"), ("roof", "gableTint"), ("doorTint",), ("windowTint",))
NOT_COLOUR = "is not a colour written #rrggbb"


def problems(content: Content) -> list[str]:
    out = []
    recipes = Path(content.root) / "kit" / "recipes"
    seen = set()
    for zone in content.zones.values():
        out += zone_problems(zone)
        for set_id in _sets_of(zone.diorama if isinstance(zone.diorama, dict) else {}):
            if f"set:{set_id}" not in seen:
                seen.add(f"set:{set_id}")
                out += set_problems(set_id, _read(Path(content.root) / "kit" / "sets" / f"{set_id}.json"))
        for recipe_id in recipes_of(zone.diorama if isinstance(zone.diorama, dict) else {}):
            if recipe_id not in seen:
                seen.add(recipe_id)
                out += recipe_problems(recipe_id, _read(recipes / f"{recipe_id}.json"))
    return out


def recipe_problems(recipe_id: str, recipe: dict) -> list[str]:
    out = []
    for path in RECIPE_TINTS:
        value = recipe
        for key in path:
            value = value.get(key) if isinstance(value, dict) else None
        if value is not None and not _colour(value):
            out.append(f"recipe {recipe_id}: {'.'.join(path)} {value!r} {NOT_COLOUR}")
    return out


def zone_problems(zone: Zone) -> list[str]:
    diorama = zone.diorama if isinstance(zone.diorama, dict) else {}
    out = []
    for tile, spec in (diorama.get("tiles3d") or {}).items():
        out += _tile(zone.id, tile, spec)
    for n, entry in enumerate(diorama.get("models") or [], start=1):
        tint = entry.get("tint") if isinstance(entry, dict) else None
        if tint is not None and not _colour(tint):
            out.append(f"zone {zone.id}: models {n} ({entry.get('set')}) tint {tint!r} {NOT_COLOUR}")
    return out


def set_problems(set_id: str, data: dict) -> list[str]:
    out = []
    for n, part in enumerate(data.get("parts") or [], start=1):
        if not isinstance(part, dict):
            continue
        tint, light = part.get("tint"), part.get("lampLight")
        if tint is not None and not _colour(tint):
            out.append(f"set {set_id}: part {n} tint {tint!r} {NOT_COLOUR}")
        if light is not None and not (isinstance(light, int | float) and 0 <= light <= 1):
            out.append(f"set {set_id}: part {n} lampLight {light!r} is a number from 0 to 1")
    return out


def _sets_of(diorama: dict) -> list[str]:
    placed = [entry.get("set") for entry in diorama.get("models") or [] if isinstance(entry, dict)]
    lists = [spec for spec in (diorama.get("tiles3d") or {}).values() if isinstance(spec, list)]
    chosen = [choice.get("set") for choices in lists for choice in choices if isinstance(choice, dict)]
    return [one for one in dict.fromkeys(placed + chosen) if isinstance(one, str)]


def _tile(zone_id: str, tile: str, spec) -> list[str]:
    head = f"zone {zone_id}: tiles3d {tile}"
    if isinstance(spec, list):
        return _choices(f"{head} choice", spec)
    run = spec.get("run") if isinstance(spec, dict) else None
    if not isinstance(run, dict):
        return []
    out = [] if run.get("tint") is None or _colour(run["tint"]) else [f"{head} run tint {run['tint']!r} {NOT_COLOUR}"]
    return out + _choices(f"{head} run top", run.get("top") or [])


def _choices(head: str, choices: list) -> list[str]:
    out = []
    for n, choice in enumerate(choices, start=1):
        tint = choice.get("tint") if isinstance(choice, dict) else None
        if tint is not None and not _colour(tint):
            out.append(f"{head} {n} tint {tint!r} {NOT_COLOUR}")
    return out


def _colour(value) -> bool:
    return isinstance(value, str) and bool(COLOUR.fullmatch(value))


def _read(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
