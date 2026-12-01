"""Readying a weapon: where it goes and what is put away for it (docs/action-panel.md section 5.5). Pure: reads the
hands, changes nothing (game/rules/hand.py makes the change; game/rules/weapons.py offers a pack weapon with the
numbers it will have once readied).

    plan(holds, content, item_id) -> Ready(hand, stow) | None
    holds_after(holds, ready, held) -> the hands once readied

- A weapon already in a hand stays there: nothing is stowed, but for a two-handed one with something in the other
  hand: that thing is stowed (a pie), and with a shield there it is refused (None).
- A two-handed weapon takes both hands (it sits in the right, the left stays empty): everything held is stowed.
  With a shield on it is refused (None).
- A Light weapon readied while a Light weapon is held, with the other hand empty, goes into that free hand: two
  Light weapons stay together (the off-hand attack, game/rules/weapons.py offhand_attacks).
- Anything else goes into the right hand (the left when the shield is in the right); whatever the other hands hold
  is stowed, a thing that is no weapon (a pie) too. A shield stays on the arm.
"""

from dataclasses import dataclass

from game.content.model import Content
from game.state.model import Held

HANDS = ("right", "left")
WEAPON_KINDS = ("melee", "ranged")


@dataclass(frozen=True)
class Ready:
    hand: str  # the hand the weapon goes into
    stow: tuple[str, ...]  # the hands whose things go into the pack first


def _stats(content: Content, item_id: str) -> dict:
    return (content.items.get(item_id) or {}).get("stats") or {}


def _held(holds: dict, hand: str) -> Held | None:
    return holds.get(hand)


def _is_shield(content: Content, held: Held | None) -> bool:
    return held is not None and _stats(content, held.item).get("cat") == "shield"


def _is_light_weapon(content: Content, held: Held | None) -> bool:
    if held is None:
        return False
    stats = _stats(content, held.item)
    return stats.get("kind") in WEAPON_KINDS and "light" in stats.get("props", [])


def _full(holds: dict, hands) -> tuple[str, ...]:
    return tuple(hand for hand in hands if _held(holds, hand) is not None)


def _beside_light(holds: dict, content: Content) -> str | None:
    """The empty hand beside a held Light weapon, or None."""
    for hand in HANDS:
        other = HANDS[1 - HANDS.index(hand)]
        if _is_light_weapon(content, _held(holds, hand)) and _held(holds, other) is None:
            return other
    return None


def plan(holds: dict, content: Content, item_id: str) -> Ready | None:
    for hand in HANDS:
        held = _held(holds, hand)
        if held is not None and held.item == item_id:
            return _in_hand(holds, content, hand, item_id)
    shield = next((hand for hand in HANDS if _is_shield(content, _held(holds, hand))), None)
    props = _stats(content, item_id).get("props", [])
    if "two-handed" in props:
        return None if shield else Ready("right", _full(holds, HANDS))
    if "light" in props:
        free = _beside_light(holds, content)
        if free is not None:
            return Ready(free, ())
    hand = "left" if shield == "right" else "right"
    return Ready(hand, _full(holds, [h for h in HANDS if h != shield]))


def _in_hand(holds: dict, content: Content, hand: str, item_id: str) -> Ready | None:
    """A weapon already held stays in its hand; a two-handed one frees the other hand (a shield there: None)."""
    other = HANDS[1 - HANDS.index(hand)]
    beside = _held(holds, other)
    if beside is None or "two-handed" not in _stats(content, item_id).get("props", []):
        return Ready(hand, ())
    return None if _is_shield(content, beside) else Ready(hand, (other,))


def holds_after(holds: dict, ready: Ready, held: Held) -> dict:
    after = {hand: thing for hand, thing in holds.items() if thing is not None and hand not in ready.stow}
    after[ready.hand] = held
    return after
