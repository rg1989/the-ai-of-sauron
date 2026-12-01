"""`prop <world> <id...> --yes "<words>" --cap <credits | $dollars> [--again] [--job <name>]`: a prop of the casting
sheet (props.py) made from its words, as the pie and the weapons were (docs/notes/pie.md): one Tripo v3
text-to-model call (model v3.1-20260211, texture on, PBR off, the detailed texture, 20000 faces; 30 credits) with
the money rules of `model` (chain.py step: the state file, the spend lines, one try a step), its raw file
art/kit/raw/<world>/<id>.model.glb, then the shrink (free) to art/kit/models/made/<id>.glb, and the skins.json and
items.json entries printed for the builder to write (a grip is set by eye, so the tool writes neither). A made prop
is never sent again; a lost shrunk file is made again for free.

    run_prop(deps, world, ids, yes, cap, again, job) -> exit code (1 when a prop stopped; the others went on)
"""

import json

from tools.figures import casting
from tools.figures.chain import Run, step
from tools.figures.deps import Deps
from tools.figures.money import Cap, Purse, Refused, consent
from tools.figures.prices import PROP, credits_text
from tools.figures.prop_shrink import shrink_prop
from tools.figures.props import entries, made
from tools.figures.state import load, save, step_status
from tools.figures.stop import Stop
from tools.figures.tripo import Tripo

SERVICE = "Tripo v3 text-to-model"


def run_prop(deps: Deps, world: str, ids: list[str], yes: str | None, cap: str | None, again: bool, job: str) -> int:
    consent(yes, cap)
    limit = Cap.parse(cap)
    props = pick(casting.load(deps.roots, world), ids)
    key = deps.env.get("TRIPO_API_KEY", "")
    if not key:
        raise Refused("TRIPO_API_KEY is not set. Nothing was sent.")
    _say_plan(deps, world, props, limit)
    tripo = Tripo(deps.web, key, deps.sleep)
    run = Run(deps, world, tripo, Purse(limit.credits(), "credits"), f"{job} ({limit.text})", yes, again)
    code = 0
    for prop in props:
        try:
            _make(run, prop)
        except Stop as stop:
            deps.say(str(stop))
            code = 1
    deps.say(f"This run spent {run.purse.spent:g} credits (cap {limit.text}).")
    return code


def pick(sheet, ids: list[str]) -> list:
    unknown = [pid for pid in ids if pid not in sheet.props]
    if unknown:
        known = ", ".join(sheet.props) or "none"
        raise casting.CastingError(f"The casting sheet of {sheet.world} has no prop {', '.join(unknown)} ({known}).")
    return [sheet.props[pid] for pid in ids]


def body_of(prop) -> dict:
    return {
        "prompt": prop.prompt,
        "model": "v3.1-20260211",
        "texture": True,
        "pbr": False,
        "texture_quality": "detailed",
        "face_limit": 20000,
    }


def _say_plan(deps: Deps, world: str, props, limit: Cap) -> None:
    total = 0
    for prop in props:
        status = step_status(load(deps.roots.state(world, prop.id)), "model")
        left = 0 if status in ("done", "sent") else PROP
        total += left
        deps.say(f"  {prop.id}: {'the model' if left else 'nothing'} to send, {credits_text(left)} at most")
    deps.say(f"This run: {credits_text(total)} at most; the cap is {limit.text}.")


def _make(run: Run, prop) -> None:
    roots = run.deps.roots
    path = roots.state(run.world, prop.id)
    state = load(path)
    if step_status(state, "model") not in ("done", "sent") and "start_balance" not in state:
        state["start_balance"] = run.tripo.balance()
        save(path, state)
    step(run, prop, state, "model", "/generation/text-to-model", body_of(prop), cost=PROP, service=SERVICE)
    out = made(roots, prop.id)
    if not out.exists():
        shrink_prop(run.deps, roots.part(run.world, prop.id, "model"), out)
    _say_entries(run.deps, prop, out)


def _say_entries(deps: Deps, prop, out) -> None:
    skin, item = entries(prop)
    deps.say(
        f"  {prop.id}: {out} ({out.stat().st_size // 1024} KB). Write these two entries by hand, then set the grip, "
        "rest and turn by eye on web/dev/weapons.html:"
    )
    deps.say(f"    content/catalog/skins.json {json.dumps(prop.id)}: {json.dumps(skin)}")
    deps.say(f"    content/catalog/items.json {json.dumps(prop.id)}: {json.dumps(item)}")
