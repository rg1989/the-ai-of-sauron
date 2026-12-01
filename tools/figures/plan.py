"""`plan <world> [id...]`: every figure of the casting sheet, which steps are done and what the rest costs. Free: it
reads the files and sends nothing, not even a balance read. A variant (variants.py) is listed after the figures,
with nothing to pay; then the props (props.py), each one text-to-model call (30 credits) and a free shrink.

    run_plan(deps, world, ids) -> 0
    figure_line(roots, world, figure, catalog) -> (the line, pictures left, credits left)
"""

import json

from tools.figures import casting, variants
from tools.figures.adopt import PLACEHOLDER
from tools.figures.prices import PICTURE_USD, STEP_KEYS, chain_credits, credits_text, dollars
from tools.figures.prop_plan import prop_line
from tools.figures.state import load, step_status

SAY = {"done": "done", "sent": "sent, not finished (it is waited for, never sent again)", "todo": "to do"}


def run_plan(deps, world: str, ids: list[str]) -> int:
    sheet = casting.load(deps.roots, world)
    things = [sheet.props[i] for i in ids if i in sheet.props] if ids else list(sheet.props.values())
    rest = [i for i in ids if i not in sheet.props]
    figure_ids, named = variants.split(sheet, rest) if ids else (list(sheet.figures), list(sheet.variants.values()))
    figures = casting.pick(sheet, figure_ids)
    path = deps.roots.catalog()
    book = json.loads(path.read_text()) if path.exists() else {}
    counts = _count(len(figures), "figure") + ", " + _count(len(named), "variant")
    deps.say(f"{world}: {counts} and {_count(len(things), 'prop')} of {deps.roots.casting(world)}")
    pictures = credits = 0
    for figure in figures:
        line, picture, left = figure_line(deps.roots, world, figure, book)
        pictures += picture
        credits += left
        deps.say(line)
    for variant in named:
        deps.say(variants.plan_line(world, variant, book))
    for thing in things:
        line, left = prop_line(deps.roots, world, thing)
        credits += left
        deps.say(line)
    picture_word = "picture" if pictures == 1 else "pictures"
    deps.say(
        f"Left to pay: {pictures} {picture_word} (about {dollars(pictures * PICTURE_USD)}) and "
        f"{credits_text(credits)} (one try each)."
    )
    return 0


def _count(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def figure_line(roots, world: str, figure, book: dict) -> tuple[str, int, int]:
    state = load(roots.state(world, figure.id))
    painted = roots.painting(world, figure.id).exists()
    parts = ["painted" if painted else "not painted"]
    parts += _chain_parts(state)
    refused = _refused(state, figure)
    if refused:
        parts.append(f"rig check refused ({refused}): paint it again once")
    parts += _free_parts(roots, world, figure, book)
    paid = {key for key in STEP_KEYS if step_status(state, key) in ("done", "sent")}
    picture = 0 if painted and not refused else 1
    left = chain_credits(figure, set() if refused else paid)
    cost = [dollars(PICTURE_USD)] if picture else []
    cost += [credits_text(left)] if left else []
    line = f"  {figure.id:<12} {'; '.join(parts)}; left: {', '.join(cost) or 'nothing to pay'}"
    return line, picture, left


def _chain_parts(state: dict) -> list[str]:
    statuses = {key: step_status(state, key) for key in STEP_KEYS}
    if all(status == "done" for status in statuses.values()):
        return ["Tripo chain done"]
    if all(status == "todo" for status in statuses.values()):
        return ["no model yet"]
    out = []
    for key, status in statuses.items():
        if status == "failed":
            out.append(f"{key} failed ({state[key]['failed']}): needs --again with new words")
        else:
            out.append(f"{key} {SAY[status]}")
    return out


def _refused(state: dict, figure) -> str:
    check = state.get("rig-check") or {}
    if not check.get("done"):
        return ""
    output = check.get("output") or {}
    if not output.get("riggable"):
        return "not riggable"
    if output.get("rig_type") != figure.rig:
        return f"rig type {output.get('rig_type')}, the sheet says {figure.rig}"
    return ""


def _free_parts(roots, world: str, figure, book: dict) -> list[str]:
    if not roots.shrunk(world, figure.id).exists():
        return ["to shrink"] if roots.part(world, figure.id, "rigged").exists() else []
    entry = book.get(f"{world}/{figure.id}")
    if not entry:
        return ["shrunk", "to adopt"]
    if entry.get("looks", PLACEHOLDER) == PLACEHOLDER:
        return ["shrunk", "adopted", "looks to write (look at the model from three sides)"]
    return ["shrunk", "adopted"]
