"""`plan <world> [<card id>...]`: every card of the picture sheet, painted or not and where, and what the rest costs.
Free: it reads the files and sends nothing.

    run_plan(deps, world, ids) -> 0
    card_line(roots, pictures, card, state) -> (the line, 1 when it is left to pay else 0)
"""

import json

from tools.figures.prices import PICTURE_USD, dollars
from tools.pictures import ground_index, places, sheet_file


def run_plan(deps, world: str, ids: list[str]) -> int:
    pictures = sheet_file.load(deps.roots, world)
    cards = sheet_file.pick(pictures, ids)
    state = read_state(deps.roots, world)
    sheet = places.shown(deps.roots, sheet_file.path_of(deps.roots, world))
    deps.say(f"{world}: {len(cards)} cards of {sheet} (act {pictures.act or 'none'})")
    left = 0
    for card in cards:
        line, todo = card_line(deps.roots, pictures, card, state)
        left += todo
        deps.say(line)
    word = "picture" if left == 1 else "pictures"
    deps.say(f"Left to pay: {left} {word} (about {dollars(left * PICTURE_USD)}) (one try each).")
    return 0


def read_state(roots, world: str) -> dict:
    path = places.state(roots, world)
    return json.loads(path.read_text()) if path.is_file() else {}


def card_line(roots, pictures, card, state: dict) -> tuple[str, int]:
    record = state.get(card.id, {})
    path = places.painted(roots, pictures, card)
    if record.get("failed"):
        status, todo = f"failed ({record['failed']}): a second try needs --again with new words", 1
    elif path:
        status, todo = f"painted ({places.shown(roots, path)}{_index_note(roots, card, path)})", 0
    else:
        status, todo = f"not painted (to {places.shown(roots, _goes_to(roots, pictures, card))})", 1
    cost = dollars(PICTURE_USD) if todo else "nothing to pay"
    return f"  {card.id:<20} {card.kind:<9} {card.aspect:<5} {status}; left: {cost}", todo


def _goes_to(roots, pictures, card):
    if card.kind == "ground":
        return places.ground_next(roots, card.zone)
    return places.scene(roots, pictures.act, card.id)


def _index_note(roots, card, path) -> str:
    if card.kind != "ground" or ground_index.has(places.index(roots), card.zone, path):
        return ""
    return "; not in the kit index: paint writes its entry, free"
