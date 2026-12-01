"""The weapon in the hand follows the attack (docs/action-panel.md section 5.5, docs/heroes.md section 1).

    draw(game, content, fig, attack, told) -> stowed  a hero's weapon attack with a weapon in the pack readies it
                                                      as part of the attack (game/rules/readying.py: the held
                                                      things are stowed, a shield stays); tells ("draw", figure id)
                                                      A held two-handed weapon beside a thing that is no shield
                                                      stows that thing; tells ("grip", figure id)
    focus_of(content, fig) -> item id | None          the hero's own focus: `"focus"` in its file (the wizards'
                                                      quarterstaff), looked up by the hero's id; None: none
    ready_focus(game, content, fig, told)             a hero casting a spell with its focus in the pack and not in
                                                      a hand readies it the same way; tells ("draw", figure id)
    throw(game, content, fig, attack, target, told, stowed)
                                                      a thrown weapon leaves the hand and lies on the target's
                                                      square, to be picked up again; tells ("thrown", ground id);
                                                      then what was stowed for it comes back into its hands;
                                                      tells ("back", figure id, (item ids))

The things stowed go to the front of the pack (right, then left).

A weapon already in a hand (but for that grip), the Unarmed Strike (a Punch) and a creature change nothing. Each
refreshes the hero's numbers (game/rules/sheets.py): a versatile weapon alone in the hands has its bigger die.
"""

from game.content.model import Content
from game.rules import readying
from game.rules.armed import THROWN, weapon_of
from game.rules.items import HANDS, new_ground_id
from game.rules.sheets import refresh
from game.state.model import Attack, Figure, Game, GroundItem


def draw(game: Game, content: Content, fig: Figure, attack: Attack, told) -> dict:
    """The things stowed for the attack's weapon, by the hand they came from ({} when none)."""
    item_id = weapon_of(attack, content)
    if fig.side == "hero" and item_id is not None:
        return _ready(game, content, fig, item_id, told)
    return {}


def focus_of(content: Content, fig: Figure) -> str | None:
    """The hero's own focus (an item is no focus by itself: a cleric's staff in the pack stays there)."""
    if fig.side != "hero":
        return None
    return (content.heroes.get(fig.id) or {}).get("focus") or None


def ready_focus(game: Game, content: Content, fig: Figure, told) -> None:
    focus = focus_of(content, fig)
    if focus is not None:
        _ready(game, content, fig, focus, told)  # nothing when it is in a hand already or not in the pack


def _ready(game: Game, content: Content, fig: Figure, item_id: str, told) -> dict:
    if any(h.item == item_id for h in fig.holds.values()):
        return _grip(game, content, fig, item_id, told)
    held = next((h for h in fig.pack if h.item == item_id), None)
    ready = readying.plan(fig.holds, content, item_id)
    if held is None or ready is None:
        return {}
    fig.pack.remove(held)
    stowed = _stow(fig, ready.stow)
    fig.holds[ready.hand] = held
    refresh(game, content, fig)
    told(("draw", fig.id))
    return stowed


def _grip(game: Game, content: Content, fig: Figure, item_id: str, told) -> dict:
    """A two-handed weapon already in a hand takes both: the thing in the other hand goes into the pack."""
    ready = readying.plan(fig.holds, content, item_id)
    if ready is None or not ready.stow:
        return {}
    stowed = _stow(fig, ready.stow)
    refresh(game, content, fig)
    told(("grip", fig.id))
    return stowed


def _stow(fig: Figure, hands) -> dict:
    """The things of these hands go to the front of the pack, in hand order: the weapon stowed last is the first
    pack weapon offered (game/rules/weapons.py), so the hero's main weapon stays near the top."""
    stowed = {hand: fig.holds.pop(hand) for hand in hands}
    fig.pack[0:0] = list(stowed.values())
    return stowed


def throw(game: Game, content: Content, fig: Figure, attack: Attack, target: Figure, told, stowed=None) -> None:
    """`stowed`: what readying the thrown weapon put away (draw's answer); it comes back once the weapon is gone."""
    if fig.side != "hero" or not attack.id.endswith(THROWN):
        return
    item_id = attack.id.removesuffix(THROWN)
    hand = next((h for h in HANDS if h in fig.holds and fig.holds[h].item == item_id), None)
    if hand is None:
        return
    held = fig.holds.pop(hand)
    lying = GroundItem(id=new_ground_id(game), item=held.item, zone=target.zone, cell=target.cell, skin=held.skin)
    game.ground.append(lying)
    refresh(game, content, fig)
    told(("thrown", lying.id))
    _back(game, content, fig, stowed or {}, told)


def _back(game: Game, content: Content, fig: Figure, stowed: dict, told) -> None:
    """The things stowed for a throw go back into their hands (each still in the pack, its hand still free)."""
    came = []
    for hand, thing in stowed.items():
        at = next((i for i, h in enumerate(fig.pack) if h is thing), None)
        if at is None or hand in fig.holds:
            continue
        fig.holds[hand] = fig.pack.pop(at)
        came.append(thing.item)
    if came:
        refresh(game, content, fig)
        told(("back", fig.id, tuple(came)))
