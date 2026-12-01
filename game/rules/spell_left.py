"""Whether a bonus-action spell could still do something on this turn (game/rules/turn_left.py ends a turn by
itself only when nothing is left).

    ready(game, content, fig, attack) -> bool

A spell with a slot needs a slot left (or a cast with no slot) and no slot spent this turn (one a turn). Then: a
heal needs a hurt friend in range; a smite a melee weapon hit just made; Hunter's Mark a foe in range when no
standing creature carries the hero's mark; a lasting spell a figure in range that does not have it yet.
"""

from game.content.model import Content
from game.rules import casting, spellbook
from game.rules.board import opposed, same_team, standing
from game.rules.grid import distance
from game.state.model import Attack, Figure, Game


def _can_pay(game: Game, content: Content, sheet: dict, attack: Attack) -> bool:
    if attack.level == 0 or spellbook.free_left(content, sheet, attack.spell) > 0:
        return True
    left = spellbook.slots_left(content, sheet)
    has_slot = any(n > 0 for lv, n in left.items() if lv >= attack.level)
    return has_slot and not (game.fight is not None and game.fight.slotted)


def _in_range(game: Game, fig: Figure, attack: Attack, friends: bool) -> list[Figure]:
    reach = max(attack.range, attack.reach)
    here = [f for f in game.figures.values() if f.zone == fig.zone and f.status == "here"]
    near = [f for f in here if distance(f.cell, fig.cell) <= reach]
    if friends:
        return [f for f in near if f.id == fig.id or same_team(f, fig)]
    return [f for f in near if opposed(fig, f) and standing(f)]


def ready(game: Game, content: Content, fig: Figure, attack: Attack) -> bool:
    sheet = game.sheets.get(fig.id) or content.heroes.get(fig.id) or {}
    entry = spellbook.spell(content, attack.spell)
    if casting._moves_mark(game, fig, attack.spell):
        return bool(_in_range(game, fig, attack, False))
    if not _can_pay(game, content, sheet, attack):
        return False
    if entry.get("smite"):
        smite = game.fight.smite if game.fight is not None else {}
        target = game.figures.get(smite.get("target", "")) if smite else None
        return target is not None and standing(target)
    if attack.roll == "heal":
        return any(f.hp < f.max_hp for f in _in_range(game, fig, attack, True))
    if attack.spell == "hunters-mark":
        marked = [f for f in game.figures.values() if any(_mine(fig, e) for e in f.effects) and standing(f)]
        return not marked and bool(_in_range(game, fig, attack, False))
    if attack.aim == "self":
        return not any(e.get("spell") == attack.spell for e in fig.effects)
    others = _in_range(game, fig, attack, attack.aim != "foe")
    return any(not any(e.get("spell") == attack.spell for e in f.effects) for f in others)


def _mine(fig: Figure, effect: dict) -> bool:
    return effect.get("by") == fig.id and effect.get("kind") == "mark"
