"""`paint <world> [<card id>...] --yes "<words>" --cap $<dollars> [--again] [--job <name>]`: one Gemini picture a
card of the picture sheet (tools/figures/gemini.py, the figure tool's own call), 2K at the card's aspect, the text
its style (or the sheet's), a space and its text. A cover, cutscene or interlude card goes to
art/cutscenes/<act>/<card>.jpg; a ground card ground-<zone> to art/kit/grounds/<zone>.jpg with its entry in the kit
index. Without ids: every card not painted yet.

The money rules are the figure tool's (tools/figures/money.py): no call without the owner's words and a cap in
dollars; a line in the spend file before each call and its real after; a painted card is never painted again; one
try a card, and a second (a failed try, or --again on a painted card) needs --again and words other than those of
the try before. --again sets an old scene card aside as <card>.old<n>.jpg; a ground painted again gets a new name
(<zone>-r<n>.jpg) and the index follows it.

    run_paint(deps, world, ids, yes, cap, again, job) -> exit code (1 when a card stopped; the others went on)
"""

import json

from tools.figures import gemini, ledger
from tools.figures.deps import Deps
from tools.figures.money import Cap, Purse, Refused, consent, second_try
from tools.figures.prices import PICTURE_USD, dollars
from tools.figures.state import save
from tools.figures.stop import Stop
from tools.pictures import ground_index, places, sheet_file

TOOL = "tools.pictures"


def run_paint(deps: Deps, world: str, ids: list[str], yes: str | None, cap: str | None, again: bool, job: str) -> int:
    consent(yes, cap)
    limit = Cap.parse(cap)
    if not limit.dollars:
        raise Refused(f"A picture's cap is in dollars (--cap '$0.30'), not {limit.text}. Nothing was sent.")
    pictures = sheet_file.load(deps.roots, world)
    cards = sheet_file.pick(pictures, ids)
    key = deps.env.get("GEMINI_API_KEY", "")
    if not key:
        raise Refused("GEMINI_API_KEY is not set. Nothing was sent.")
    todo = [card for card in cards if again or not places.painted(deps.roots, pictures, card)]
    deps.say(f"This run: {len(todo)} pictures, about {dollars(len(todo) * PICTURE_USD)}; the cap is {limit.text}.")
    purse = Purse(limit.amount, "dollars")
    run = {"deps": deps, "pictures": pictures, "purse": purse, "yes": yes, "again": again, "key": key}
    run["job"] = f"{job} ({limit.text})"
    code = 0
    for card in cards:
        try:
            _paint_one(run, card)
        except Stop as stop:
            deps.say(str(stop))
            code = 1
    deps.say(f"This run spent about {dollars(purse.spent)} (cap {limit.text}).")
    return code


def _load_state(deps: Deps, world: str) -> dict:
    path = places.state(deps.roots, world)
    return json.loads(path.read_text()) if path.is_file() else {}


def _paint_one(run: dict, card) -> None:
    deps, pictures = run["deps"], run["pictures"]
    state = _load_state(deps, pictures.world)
    record = state.get(card.id, {})
    old = places.painted(deps.roots, pictures, card)
    if record.get("failed"):
        second_try(record, run["yes"], run["again"], f"{card.id} picture")
    elif old:
        if not run["again"]:
            deps.say(f"  {card.id}: painted before ({places.shown(deps.roots, old)})")
            _index_if_missing(deps, card, old)
            return
        _new_words(record, run["yes"], card.id)
        record = {"tries": max(record.get("tries", 0), 1)}
        if card.kind != "ground":
            deps.say(f"  {card.id}: the old picture is set aside as {places.set_aside(old).name}")
    _paint(run, card, state, record.get("tries", 0) + 1)


def _new_words(record: dict, yes: str, cid: str) -> None:
    if record.get("yes") and record["yes"].strip() == yes.strip():
        raise Refused(
            f"{cid}: painting again needs the owner's new words, not those of the kept try. Nothing was sent."
        )


def _paint(run: dict, card, state: dict, tries: int) -> None:
    deps, pictures = run["deps"], run["pictures"]
    roots, world = deps.roots, pictures.world
    what = f"scene card `{card.id}` ({card.kind}, {world}), try {tries}"
    run["purse"].take(PICTURE_USD, f"{card.id}'s picture ({dollars(PICTURE_USD)})")
    row = ledger.Row(deps.now(), run["job"], gemini.service(card.aspect), what, dollars(PICTURE_USD))
    ledger.add(roots.spend, row, tool=TOOL)
    try:
        image, usage = gemini.paint(deps.web, run["key"], sheet_file.text_of(pictures, card), card.aspect)
    except (gemini.PaintFailed, OSError, ValueError) as error:
        state[card.id] = {"tries": tries, "failed": str(error)[:200], "yes": run["yes"]}
        save(places.state(roots, world), state)
        ledger.settle(roots.spend, what, f"FAILED ({str(error)[:120]}); counted as about {dollars(PICTURE_USD)}")
        raise Stop(f"  {card.id}: no picture ({error}). A second try needs --again with new words.") from None
    path = _target(roots, pictures, card)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_bytes(image)
    part.replace(path)
    state[card.id] = {"tries": tries, "yes": run["yes"]}
    save(places.state(roots, world), state)
    real = f"about {dollars(PICTURE_USD)} (the API gives no price: {gemini.tokens_text(usage)})"
    ledger.settle(roots.spend, what, real)
    if card.kind == "ground":
        ground_index.put(places.index(roots), card.zone, ground_index.entry_of(path, deps.now()[:10], PICTURE_USD))
    deps.say(f"  {card.id}: painted, {places.shown(roots, path)} ({len(image) // 1024} KB)")


def _target(roots, pictures, card):
    if card.kind == "ground":
        return places.ground_next(roots, card.zone)
    return places.scene(roots, pictures.act, card.id)


def _index_if_missing(deps: Deps, card, path) -> None:
    """A ground painted before (by hand) that the kit index lacks gets its entry, for free."""
    index_file = places.index(deps.roots)
    if card.kind != "ground" or ground_index.has(index_file, card.zone, path):
        return
    ground_index.put(index_file, card.zone, ground_index.entry_of(path, deps.now()[:10], PICTURE_USD))
    deps.say(f"  {card.id}: its entry grounds.{card.zone} is written into {places.shown(deps.roots, index_file)}")
