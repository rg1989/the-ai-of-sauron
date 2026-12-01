"""What a hero can attack with now (play-1: a dropped quarterstaff was still offered and rolled).

attacks_of(fig, content) -> the figure's attacks it can make with what it has. A hero's attack that is a weapon of
the catalogue (its id is an item id, or "<item>-thrown") needs that item in a hand or the pack. A hero's attacks are
derived from what it holds and can draw (game/rules/weapons.py, refreshed after every change: game/rules/sheets.py);
this filter keeps a figure made by hand honest. A weapon held in a hand that has only a thrown attack can also stab
with it ("dagger-thrown" gives a melee "dagger"). Spells and a creature's own attacks (claws) need no item.
weapon_refusal says in words why a weapon attack is not to hand: not carried, no free hand to draw it, or a
two-handed weapon with the other hand full.
"""

from dataclasses import replace

from game.content.model import Content
from game.rules import ammo
from game.state.model import Attack, Figure

THROWN = "-thrown"
OFFHAND = "-offhand"  # the extra attack of a second Light weapon (game/rules/turn_cost.py)
WEAPON_KINDS = ("melee", "ranged")


def weapon_of(attack: Attack, content: Content) -> str | None:
    """The catalogue item an attack is made with, or None (a spell, claws)."""
    if attack.kind == "spell":
        return None
    base = attack.id.removesuffix(OFFHAND)
    for item_id in (base, base.removesuffix(THROWN)):
        if _is_weapon(content.items.get(item_id)):
            return item_id
    return None


def has_item(fig: Figure, item_id: str) -> bool:
    return any(h.item == item_id for h in [*fig.holds.values(), *fig.pack])


def attacks_of(fig: Figure, content: Content) -> list[Attack]:
    if fig.side != "hero":
        return fig.attacks
    found = []
    for attack in fig.attacks:
        weapon = weapon_of(attack, content)
        if weapon is None or (has_item(fig, weapon) and ammo.has_ammo(fig.holds, fig.pack, content, weapon)):
            found.append(attack)
    return found + _stabs(fig, content, found)


def _stabs(fig: Figure, content: Content, found: list[Attack]) -> list[Attack]:
    """A melee attack for each held weapon that the sheet only throws."""
    have = {a.id for a in found}
    held = {h.item for h in fig.holds.values()}
    extra = []
    for attack in found:
        item_id = attack.id.removesuffix(THROWN)
        if attack.id.endswith(THROWN) and item_id in held and item_id not in have:
            use = melee_use(content.items[item_id], "dagger")
            extra.append(replace(attack, id=item_id, kind="melee", reach=1, range=0, use=use))
            have.add(item_id)
    return extra


def weapon_refusal(fig: Figure, content: Content, attack_id: str) -> str | None:
    """Why the hero cannot make the weapon attack `attack_id` with what it has now, or None (not a weapon's)."""
    if fig.side != "hero" or any(a.id == attack_id for a in attacks_of(fig, content)):
        return None
    base = attack_id.removesuffix(OFFHAND)
    item_id = next((i for i in (base, base.removesuffix(THROWN)) if _is_weapon(content.items.get(i))), None)
    if item_id is None:
        return None
    name = content.items[item_id].get("name", item_id)
    if not ammo.has_ammo(fig.holds, fig.pack, content, item_id):
        return ammo.missing(fig, content, item_id)
    two = "two-handed" in (content.items[item_id].get("stats") or {}).get("props", [])
    held = [hand for hand, h in fig.holds.items() if h.item == item_id]
    if held:
        return f"{fig.name} needs both hands for the {name}: the other hand is full." if two else None
    if any(h.item == item_id for h in fig.pack):
        if two:
            return f"{fig.name} needs both hands free to draw the {name}."
        return f"{fig.name} has no free hand to draw the {name}."
    return f"{fig.name} has no {name} to hand."


def _is_weapon(item: dict | None) -> bool:
    return bool(item) and (item.get("stats") or {}).get("kind") in WEAPON_KINDS


def melee_use(item: dict, default: str) -> str:
    """The use of a weapon struck with in melee: a thrown one (a javelin) thrusts as a spear."""
    use = item.get("use", default)
    return "spear" if use == "thrown" else use
