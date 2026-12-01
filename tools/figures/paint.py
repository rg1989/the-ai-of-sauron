"""`paint <world> <id...> --yes "<words>" --cap $<dollars> [--again] [--job <name>]`: one Gemini picture a figure,
style + look + pose of the casting sheet, to art/kit/raw/<world>/<id>.jpg. A painted figure is not painted again;
--again (with new words) paints it again and first sets the old try aside as <id>.old<n>.* (the painting, the state
file and Tripo's files), so the chain of the new painting starts afresh.

    run_paint(deps, world, ids, yes, cap, again, job) -> exit code (1 when a figure stopped)
"""

from tools.figures import casting, gemini, ledger
from tools.figures.deps import Deps
from tools.figures.money import Cap, Purse, Refused, consent, second_try
from tools.figures.prices import PICTURE_USD, dollars
from tools.figures.roots import Roots
from tools.figures.state import load, save
from tools.figures.stop import Stop

ASIDE = ("jpg", "state.json", "model.glb", "rig.glb", "rigged.glb")


def run_paint(deps: Deps, world: str, ids: list[str], yes: str | None, cap: str | None, again: bool, job: str) -> int:
    consent(yes, cap)
    limit = Cap.parse(cap)
    if not limit.dollars:
        raise Refused(f"A picture's cap is in dollars (--cap '$0.20'), not {limit.text}. Nothing was sent.")
    sheet = casting.load(deps.roots, world)
    figures = casting.pick(sheet, ids)
    key = deps.env.get("GEMINI_API_KEY", "")
    if not key:
        raise Refused("GEMINI_API_KEY is not set. Nothing was sent.")
    todo = [f for f in figures if again or not deps.roots.painting(world, f.id).exists()]
    deps.say(f"This run: {len(todo)} pictures, about {dollars(len(todo) * PICTURE_USD)}; the cap is {limit.text}.")
    purse = Purse(limit.amount, "dollars")
    code = 0
    for figure in figures:
        try:
            _paint_one(deps, sheet, figure, purse, yes, again, f"{job} ({limit.text})", key)
        except Stop as stop:
            deps.say(str(stop))
            code = 1
    deps.say(f"This run spent about {dollars(purse.spent)} (cap {limit.text}).")
    return code


def _paint_one(deps: Deps, sheet, figure, purse: Purse, yes: str, again: bool, job: str, key: str) -> None:
    roots, world = deps.roots, sheet.world
    path = roots.painting(world, figure.id)
    state = load(roots.state(world, figure.id))
    record = state.get("paint", {})
    if record.get("failed"):
        second_try(record, yes, again, f"{figure.id} painting")
    elif path.exists():
        if not again:
            deps.say(f"  {figure.id}: painted before ({path})")
            return
        _new_words(record, yes, figure.id)
        state = {"paint": {"tries": max(record.get("tries", 0), 1)}}
        deps.say(f"  {figure.id}: the old try is set aside as {figure.id}.old{_set_aside(roots, world, figure.id)}.*")
    tries = state.get("paint", {}).get("tries", 0) + 1
    what = f"{figure.name} ({world}/{figure.id}), painting, try {tries}"
    purse.take(PICTURE_USD, f"{figure.id}'s painting ({dollars(PICTURE_USD)})")
    ledger.add(roots.spend, ledger.Row(deps.now(), job, gemini.SERVICE, what, dollars(PICTURE_USD)))
    try:
        image, usage = gemini.paint(deps.web, key, casting.prompt(sheet, figure))
    except (gemini.PaintFailed, OSError, ValueError) as error:
        state["paint"] = {"tries": tries, "failed": str(error)[:200], "yes": yes}
        save(roots.state(world, figure.id), state)
        ledger.settle(roots.spend, what, f"FAILED ({str(error)[:120]}); counted as about {dollars(PICTURE_USD)}")
        raise Stop(f"{figure.id}: no picture ({error}). A second try needs --again with new words.") from None
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_bytes(image)
    part.replace(path)
    state["paint"] = {"tries": tries, "yes": yes}
    save(roots.state(world, figure.id), state)
    ledger.settle(
        roots.spend, what, f"about {dollars(PICTURE_USD)} (the API gives no price: {gemini.tokens_text(usage)})"
    )
    deps.say(f"  {figure.id}: painted, {path} ({len(image) // 1024} KB)")


def _new_words(record: dict, yes: str, fid: str) -> None:
    if record.get("yes") and record["yes"].strip() == yes.strip():
        raise Refused(
            f"{fid}: painting again needs the owner's new words, not those of the kept try. Nothing was sent."
        )


def _set_aside(roots: Roots, world: str, fid: str) -> int:
    raw = roots.raw(world)
    n = 1
    while (raw / f"{fid}.old{n}.jpg").exists():
        n += 1
    for suffix in ASIDE:
        old = raw / f"{fid}.{suffix}"
        if old.exists():
            old.rename(raw / f"{fid}.old{n}.{suffix}")
    return n
