"""A prop's line in `plan` (plan.py): its model step, its shrunk file, its skin entry, and what is left to pay.
Free: it reads the files only.

    prop_line(roots, world, prop) -> (the line, credits left)
"""

import json

from tools.figures.prices import PROP, credits_text
from tools.figures.props import made
from tools.figures.state import load, step_status

SAY = {"done": "model done", "sent": "model sent, not finished (it is waited for, never sent again)"}


def prop_line(roots, world: str, prop) -> tuple[str, int]:
    state = load(roots.state(world, prop.id))
    status = step_status(state, "model")
    if status == "failed":
        parts = [f"model failed ({state['model']['failed']}): needs --again with new words"]
    else:
        parts = [SAY.get(status, "no model yet")]
    if made(roots, prop.id).exists():
        parts.append(f"shrunk (art/kit/models/made/{prop.id}.glb)")
        parts.append("in skins.json" if _skinned(roots, prop.id) else "skin and item entries to write")
    elif status == "done":
        parts.append("to shrink (prop runs it, free)")
    left = 0 if status in ("done", "sent") else PROP
    cost = credits_text(left) if left else "nothing to pay"
    return f"  {prop.id:<12} prop, {prop.name!r} length {prop.length:g}; {'; '.join(parts)}; left: {cost}", left


def _skinned(roots, pid: str) -> bool:
    path = roots.content / "catalog" / "skins.json"
    return path.is_file() and pid in json.loads(path.read_text())
