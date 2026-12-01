"""The props of a casting sheet: things that change hands (a stake, a mirror), made from words, not from a painting:
`"props": {"<id>": {"name": "ash stake", "prompt": "<a single object, plain background>", "length": 0.3}}`.
`length` is the held thing's length as a part of the figure's height (content/catalog/skins.json), 0.3 when left
out. The made file goes to the made pack, art/kit/models/made/<id>.glb, beside the weapons and the pie.

    read_props(rows, taken, problems) -> {id: Prop}   each wrong row adds a sentence; taken: the figure and variant ids
    made(roots, id) -> art/kit/models/made/<id>.glb
    entries(prop) -> (the skins.json entry, the items.json entry)   to write by hand: a grip is set by eye
"""

from dataclasses import dataclass
from pathlib import Path

FIELDS = ("name", "prompt", "length")
LENGTH = 0.3


@dataclass(frozen=True)
class Prop:
    id: str
    name: str
    prompt: str
    length: float = LENGTH


def read_props(rows: dict, taken, problems: list[str]) -> dict:
    out = {}
    for pid, row in rows.items():
        if pid in taken:
            problems.append(f"{pid}: it is a figure and a prop; give the prop another id")
        extra = [key for key in row if key not in FIELDS]
        if extra:
            problems.append(f"{pid}: a prop gives only {', '.join(FIELDS)}, not {', '.join(extra)}")
        for key in ("name", "prompt"):
            if not str(row.get(key, "")).strip():
                problems.append(f"{pid}: no {key}")
        length = row.get("length", LENGTH)
        if not isinstance(length, int | float) or length <= 0:
            problems.append(f"{pid}: length must be a number above 0 (a part of the figure's height)")
        out[pid] = Prop(pid, row.get("name", ""), row.get("prompt", ""), length)
    return out


def made(roots, pid: str) -> Path:
    return roots.art / "kit" / "models" / "made" / f"{pid}.glb"


def entries(prop: Prop) -> tuple[dict, dict]:
    skin = {"model": f"made/{prop.id}.glb", "length": prop.length, "grip": 0.5, "rest": "forward", "hand": "right"}
    words = [prop.name] + ([prop.name.split()[-1]] if " " in prop.name else [])
    item = {
        "name": prop.name,
        "icon": "purse",
        "words": words,
        "slot": "hand",
        "use": "trinket",
        "skin": prop.id,
        "stats": {},
        "about": "WRITE WHAT IT IS",
    }
    return skin, item
