"""Spells, lightly (docs/integration.md section 9): uses a day, a spell that always hits, and a heal.

An attack entry has a `roll`: "attack" (against AC, game/rules/attack.py), "auto" (always hits and rolls only its
damage: magic missile) or "heal" (restores hp to the caster's own side within range, up to max_hp, and wakes a
down hero: healing word). An entry with `uses` > 0 can be used that many times a day; what a figure has used lives
on it (Figure.used) and a spent one is refused by name ("Roman has no magic missile left."). In a fight only the
figure whose turn it is attacks or casts, once (its action).
"""

from game.content.model import Content
from game.rules import turn_cost
from game.rules.board import open_doors, same_team, standing
from game.rules.dice import roll as roll_dice
from game.rules.events import Events
from game.rules.grid import distance, facing, line_of_sight
from game.state.model import Attack, Figure, Game


def uses_left(fig: Figure, attack: Attack) -> int | None:
    """The uses left today; None when the attack is at will."""
    if attack.uses <= 0:
        return None
    return max(0, attack.uses - fig.used.get(attack.id, 0))


def spent_refusal(fig: Figure, attack: Attack) -> str | None:
    if uses_left(fig, attack) == 0:
        return f"{fig.name} has no {attack.name} left."
    return None


def spend(fig: Figure, attack: Attack) -> None:
    """Count one use of an attack that has uses (an at-will attack is never counted)."""
    if attack.uses > 0:
        fig.used[attack.id] = fig.used.get(attack.id, 0) + 1


def turn_refusal(game: Game, me: Figure, attack: Attack | None = None, content: Content | None = None) -> str | None:
    """In a fight only the figure whose turn it is attacks or casts, with its action or its bonus action
    (game/rules/turn_cost.py)."""
    return turn_cost.refusal(game, content, me, attack)


def auto_roll(attack: Attack, target: Figure, rng=None) -> dict:
    """The roll of a spell that always hits: no d20, only its damage (the attack_roll fields)."""
    return {
        "rolls": [],
        "natural": 0,
        "bonus": 0,
        "total": 0,
        "target_ac": target.ac,
        "adv": False,
        "dis": False,
        "hit": True,
        "crit": False,
        "damage": roll_dice(attack.damage, rng),
    }


def heal(game: Game, content: Content, me: Figure, target_id: str, attack: Attack, rng=None, on_event=None):
    """`me` heals `target_id` with `attack` (a "heal" entry). Returns the attack.resolve fields plus "healed" and
    "rose" (it was down), the events [("heal", target)] told to `on_event` once the hp is up; or a reason, nothing
    changed."""
    target = game.figures.get(target_id)
    why = _healer(me) or _patient(me, target, target_id, attack) or turn_refusal(game, me, attack, content)
    why = why or spent_refusal(me, attack) or _range(game, content, me, target, attack)
    if why:
        return why
    roll = roll_dice(attack.damage, rng)
    before, rose = target.hp, target.down
    target.hp = min(target.max_hp, target.hp + roll["total"])
    target.down = False
    spend(me, attack)
    turn_cost.pay(game, content, me, attack)
    if target.id != me.id:
        me.facing = facing(me.cell, target.cell)
    if game.fight is not None:
        game.fight.smite = {}
    told = Events(on_event)
    told(("heal", target.id))
    return {
        "by": me.id,
        "target": target.id,
        "attack": attack.id,
        "use": attack.use,
        "kind": attack.kind,
        "roll": {**auto_roll(attack, target), "damage": roll},
        "hit": True,
        "crit": False,
        "damage": 0,
        "healed": target.hp - before,
        "rose": rose,
        "adv": False,
        "dis": False,
        "events": told.list,
    }


def _healer(me: Figure) -> str | None:
    if not standing(me):
        return f"{me.name} cannot cast now."
    return None


def _patient(me: Figure, target: Figure | None, target_id: str, attack: Attack) -> str | None:
    if target is None or target.status != "here" or target.zone != me.zone:
        return f"{target.name if target else target_id} is not here."
    if target.id != me.id and not same_team(me, target):
        return f"{target.name} is not on {me.name}'s side."
    if target.hp >= target.max_hp:
        return f"{target.name} is not hurt."
    return None


def _range(game: Game, content: Content, me: Figure, target: Figure, attack: Attack) -> str | None:
    gap = distance(me.cell, target.cell)
    if gap > (attack.range or attack.reach):
        return f"{target.name} is out of range of the {attack.name} ({gap} squares)."
    if gap and not line_of_sight(content.zones[me.zone], me.cell, target.cell, open_doors(game, me.zone)):
        return f"{me.name} cannot see {target.name} from there."
    return None
