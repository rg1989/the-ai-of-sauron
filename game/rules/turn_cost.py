"""What an attack, a spell or a feature costs of a turn: the action, the bonus action or nothing (SRD 5.2.1).

    refusal(game, content, me, attack) -> str | None   why it cannot be done on this turn now, or None
    pay(game, content, me, attack)                      the turn pays for it (outside a fight nothing is counted)

In a fight only the figure whose turn it is acts. A turn has one action and one bonus action. An attack with a Light
weapon (the Attack action) lets the other hand's Light weapon make one extra attack as a bonus action, its damage
without the ability modifier unless that is negative (game/rules/weapons.py; Two-Weapon Fighting adds it): its id
ends in "-offhand", once a turn. With the Nick mastery that extra attack is part of the Attack action (`free`: no
bonus action). Action Surge costs nothing (`free`). A foe's opportunity attack is its reaction, off its turn: no
refusal, nothing paid (game/rules/opportunity.py).
"""

from game.content.model import Content
from game.rules.armed import OFFHAND, weapon_of
from game.rules.items import HANDS
from game.state.model import Attack, Figure, Game

EXTRA = "light-extra"  # Fight.once: the turn's one extra attack of the Light property is made


def refusal(game: Game, content: Content, me: Figure, attack: Attack | None = None) -> str | None:
    fight = game.fight
    if fight is None or fight.reacting == me.id:  # an opportunity attack is the foe's reaction, off its turn
        return None
    if fight.current != me.id:
        return f"It is not {me.name}'s turn."
    if attack is not None and attack.free:
        return _offhand_refusal(game, content, me, attack)
    if attack is not None and attack.bonus:
        if fight.bonus_used:
            return f"{me.name} has already used the bonus action this turn."
        return _offhand_refusal(game, content, me, attack)
    if fight.action_used:
        return f"{me.name} has already used the action this turn."
    return None


def _offhand_refusal(game: Game, content: Content, me: Figure, attack: Attack) -> str | None:
    if not attack.id.endswith(OFFHAND):
        return None
    fight = game.fight
    if EXTRA in fight.once:
        return f"{me.name} has already made the extra attack of a light weapon this turn."
    item = weapon_of(attack, content)
    name = content.items.get(item, {}).get("name", item)
    if not fight.light:
        return f"{me.name} can strike with a second light weapon only after attacking with a light one this turn."
    other = HANDS[1 - HANDS.index(fight.light)]
    held = me.holds.get(other)
    if held is None or held.item != item:
        return f"The {name} must be in {me.name}'s other hand for the extra attack."
    return None


def pay(game: Game, content: Content, me: Figure, attack: Attack) -> None:
    fight = game.fight
    if fight is not None and fight.reacting == me.id:
        return  # a reaction (game/rules/opportunity.py) costs nothing of the turn
    if fight is not None and attack.id.endswith(OFFHAND):
        fight.once.append(EXTRA)
    if fight is None or attack.free:
        return
    if attack.bonus:
        fight.bonus_used = True
        return
    fight.action_used = True
    hand = _light_hand(content, me, attack)
    if hand:
        fight.light = hand


def _light_hand(content: Content, me: Figure, attack: Attack) -> str:
    """The hand holding the Light weapon this attack was made with ("" when it is not one)."""
    item = weapon_of(attack, content)
    stats = (content.items.get(item, {}) or {}).get("stats") or {}
    if item is None or "light" not in stats.get("props", []):
        return ""
    return next((hand for hand in HANDS if me.holds.get(hand) and me.holds[hand].item == item), "")
