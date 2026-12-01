"""Gear and damage rules of the content (the fix round, SRD 5.2.1).

    problems(content) -> list[str]

- A hero's inventory entry may carry `count` (8 javelins): a whole number of 1 or more.
- A weapon's `ammo` (a bow's "arrow") names an item; a hero who carries such a weapon carries its ammunition.
- A hero's `focus` (the item a spell readies, game/rules/hand.py) is an item of its inventory.
- A kind's `immune` and `resist` name damage types of the book; its `blindsight` is a number of squares.
"""

from game.content.model import Content

DAMAGE_TYPES = frozenset(
    "acid bludgeoning cold fire force lightning necrotic piercing poison psychic radiant slashing thunder".split()
)


def problems(content: Content) -> list[str]:
    out = []
    for item_id, item in sorted(content.items.items()):
        ammo = (item.get("stats") or {}).get("ammo")
        if ammo and ammo not in content.items:
            out.append(f"item {item_id}: ammo {ammo} is not in catalog/items.json")
    for hero_id, sheet in sorted(content.heroes.items()):
        out += _hero(content, hero_id, sheet)
    for kind_id, kind in sorted(content.kinds.items()):
        out += _kind(kind_id, kind)
    return out


def _entries(sheet: dict) -> list[dict]:
    return [e if isinstance(e, dict) else {"item": e} for e in sheet.get("inventory") or []]


def _hero(content: Content, hero_id: str, sheet: dict) -> list[str]:
    who = f"hero {hero_id}"
    out = []
    entries = _entries(sheet)
    for entry in entries:
        count = entry.get("count", 1)
        if not isinstance(count, int) or isinstance(count, bool) or count < 1:
            out.append(f"{who}: inventory {entry.get('item')} count {count} is not a whole number of 1 or more")
    carried = {e.get("item") for e in entries}
    for item_id in [e.get("item") for e in entries]:
        ammo = ((content.items.get(item_id) or {}).get("stats") or {}).get("ammo")
        if ammo and ammo not in carried:
            out.append(f"{who}: carries a {item_id} but no {ammo}")
    focus = sheet.get("focus")
    if focus is not None and focus not in carried:
        out.append(f"{who}: focus {focus} is not in the inventory")
    return out


def _kind(kind_id: str, kind: dict) -> list[str]:
    out = []
    for key in ("immune", "resist"):
        for dtype in kind.get(key, []):
            if dtype not in DAMAGE_TYPES:
                out.append(f"kind {kind_id}: {key} {dtype} is not a damage type")
    sight = kind.get("blindsight", 0)
    if not isinstance(sight, int) or sight < 0:
        out.append(f"kind {kind_id}: blindsight {sight} is not a number of squares")
    return out
