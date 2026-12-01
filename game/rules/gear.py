"""Switching what a hero holds and wears, by the SRD 5.2.1 (docs/heroes.md section 3).

    equip(game, content, fig, item_id, slot=None) -> {"slot", "stowed", "text"} | why not
    stow(game, content, fig, slot_or_item) -> {"slot", "item", "text"} | why not
    take_off_for_drop(game, fig, item_id) -> Held | None | why not            the worn armour a drop takes off
    slots_for(content, item_id, in_fight) -> the slots the item may go to now
    kind_of(content, item_id) -> "weapon" | "armour" | "shield" | "thing"

The slots are the two hands and the body (the catalogue's slots: "hand" and "body"). A weapon, a shield or any
plain thing goes in a hand, body armour on the body. Equip takes the item from the pack (or from another slot);
what was in the slot goes to the pack, and a two-handed weapon empties the other hand. Outside a fight it is free.
In a fight (on the hero's turn: the floor sees to that) a draw or a stow of a thing is an object interaction: the
first of a turn is free (Fight.handled), each more takes the action; a shield takes the action (the book: donning
or doffing a shield is an action); body armour takes minutes and is refused. The numbers follow (sheets.refresh).
"""

from game.content.model import Content
from game.rules.sheets import refresh
from game.state.model import Figure, Game, Held

HANDS = ("right", "left")
SLOTS = (*HANDS, "body")
SLOT_WORDS = {"right": "the right hand", "left": "the left hand", "body": "the body"}
ARMOUR_IN_FIGHT = "Armour takes minutes to change: not in a fight."


def _item(content: Content, item_id: str) -> dict:
    return content.items.get(item_id, {}) or {}


def kind_of(content: Content, item_id: str) -> str:
    item = _item(content, item_id)
    stats = item.get("stats") or {}
    if stats.get("cat") == "shield":
        return "shield"
    if item.get("use") == "armor" or item.get("slot") == "body":
        return "armour"
    return "weapon" if stats.get("kind") in ("melee", "ranged") else "thing"


def slots_for(content: Content, item_id: str, in_fight: bool) -> list[str]:
    if kind_of(content, item_id) == "armour":
        return [] if in_fight else ["body"]
    return list(HANDS)


def _name(content: Content, item_id: str) -> str:
    return _item(content, item_id).get("name", item_id)


def _two_handed(content: Content, item_id: str) -> bool:
    return "two-handed" in (_item(content, item_id).get("stats") or {}).get("props", [])


def _slot_of(fig: Figure, item_id: str) -> str | None:
    for slot, held in [*fig.holds.items(), *fig.wears.items()]:
        if held.item == item_id and slot in SLOTS:
            return slot
    return None


def _default_slot(content: Content, fig: Figure, item_id: str) -> str:
    kind = kind_of(content, item_id)
    if kind == "armour":
        return "body"
    if kind == "shield":
        return "left"
    return next((hand for hand in HANDS if hand not in fig.holds), "right")


def _get(fig: Figure, slot: str) -> Held | None:
    return fig.wears.get(slot) if slot == "body" else fig.holds.get(slot)


def _put(fig: Figure, slot: str, held: Held | None) -> None:
    place = fig.wears if slot == "body" else fig.holds
    if held is None:
        place.pop(slot, None)
    else:
        place[slot] = held


def _from_pack(fig: Figure, item_id: str) -> Held | None:
    held = next((h for h in fig.pack if h.item == item_id), None)
    if held is not None:
        fig.pack.remove(held)
    return held


def equip(game: Game, content: Content, fig: Figure, item_id: str, slot: str | None = None):
    slot = slot or _default_slot(content, fig, item_id)
    if slot not in SLOTS:
        return "A thing goes in the right hand, the left hand or on the body."
    if slot not in slots_for(content, item_id, False):
        return f"The {_name(content, item_id)} cannot go in {SLOT_WORDS[slot]}."
    was = _slot_of(fig, item_id)
    if was == slot:
        return f"{fig.name} has the {_name(content, item_id)} there already."
    if was is None and not any(h.item == item_id for h in fig.pack):
        return f"{fig.name} has no {_name(content, item_id)} in the pack."
    out = [h.item for h in (_get(fig, slot),) if h is not None]
    other = HANDS[1 - HANDS.index(slot)] if slot in HANDS else None
    if other and other != was and _two_handed(content, item_id) and fig.holds.get(other):
        out.append(fig.holds[other].item)
    why = _price(game, content, fig, [item_id, *out])
    if why:
        return why
    held = _take(fig, was, item_id)
    stowed = _clear(fig, slot)
    if other and other != was and _two_handed(content, item_id):
        stowed += _clear(fig, other)
    _put(fig, slot, held)
    refresh(game, content, fig)
    return {"slot": slot, "stowed": stowed, "text": _equip_words(content, fig, item_id)}


def _take(fig: Figure, was: str | None, item_id: str) -> Held:
    if was is None:
        return _from_pack(fig, item_id)
    held = _get(fig, was)
    _put(fig, was, None)
    return held


def _clear(fig: Figure, slot: str) -> list[str]:
    held = _get(fig, slot)
    if held is None:
        return []
    _put(fig, slot, None)
    fig.pack.append(held)
    return [held.item]


def stow(game: Game, content: Content, fig: Figure, what: str):
    """`what` is a slot ("right", "left", "body") or an item id the hero holds or wears."""
    slot = what if what in SLOTS else _slot_of(fig, what)
    if slot is None:
        return f"{fig.name} holds or wears no {_name(content, what)}."
    held = _get(fig, slot)
    if held is None:
        return f"{fig.name} holds nothing in {SLOT_WORDS[slot]}." if slot in HANDS else f"{fig.name} wears no armour."
    why = _price(game, content, fig, [held.item])
    if why:
        return why
    _clear(fig, slot)
    refresh(game, content, fig)
    return {"slot": slot, "item": held.item, "text": _stow_words(content, fig, held.item)}


def take_off_for_drop(game: Game, fig: Figure, item_id: str):
    """A drop of worn armour takes it off first (not in a fight). Returns the Held, None (not worn) or why not."""
    held = fig.wears.get("body")
    if held is None or held.item != item_id:
        return None
    if game.fight is not None:
        return ARMOUR_IN_FIGHT
    del fig.wears["body"]
    return held


def _price(game: Game, content: Content, fig: Figure, items: list[str]) -> str | None:
    """What a change costs in a fight, paid here; why not when it cannot be paid (then nothing is paid)."""
    battle = game.fight
    if battle is None:
        return None
    kinds = [kind_of(content, item_id) for item_id in items]
    if "armour" in kinds:
        return ARMOUR_IN_FIGHT
    if "shield" in kinds:
        return _spend_action(game, "A shield takes the action")
    free = 0 if battle.handled else 1
    if len(items) > free:
        why = _spend_action(game, f"{fig.name} has drawn or stowed a thing this turn already")
        if why:
            return why
    battle.handled = battle.handled or free == 1
    return None


def interaction(game: Game, fig: Figure) -> str | None:
    """A hero picks a thing up on its turn in a fight: the turn's one free object interaction (shared with a draw or
    a stow), else the action. Why not when both are used (then nothing is paid)."""
    battle = game.fight
    if battle is None or fig.side != "hero" or battle.current != fig.id:
        return None
    if not battle.handled:
        battle.handled = True
        return None
    return _spend_action(game, f"{fig.name} has handled a thing this turn already")


def _spend_action(game: Game, reason: str) -> str | None:
    if game.fight.action_used:
        return f"{reason}, and the action is spent."
    game.fight.action_used = True
    return None


def _equip_words(content: Content, fig: Figure, item_id: str) -> str:
    name = _name(content, item_id)
    kind = kind_of(content, item_id)
    if kind == "armour":
        return f"{fig.name} puts on the {name}."
    if kind == "shield":
        return f"{fig.name} takes up the {name}."
    verb = "draws" if kind == "weapon" else "takes out"
    return f"{fig.name} {verb} the {name}."


def _stow_words(content: Content, fig: Figure, item_id: str) -> str:
    name = _name(content, item_id)
    if kind_of(content, item_id) == "armour":
        return f"{fig.name} takes off the {name}."
    return f"{fig.name} puts the {name} away."
