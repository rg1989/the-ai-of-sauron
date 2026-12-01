"""The class features a hero uses from the turn bar, as attack entries with "group": "feature" (docs/heroes.md 2).

    entries(sheet) -> [attack dict]                        the features the hero has that it can use on the board
    use(game, content, me, target_id, attack, rng, on_event) -> result | reason

By the SRD 5.2.1:
- Second Wind (fighter, bonus action): the fighter regains 1d10 + its fighter level hit points.
- Action Surge (fighter, no action): on its turn the fighter takes one more action. Asked for once the action is
  used, so it is never wasted; only in a fight (outside one nobody has turns).
- Lay on Hands (paladin, bonus action): touch a creature (or yourself) and restore hit points from the pool of
  5 x paladin level. The board gives what the creature is missing, as much as the pool holds.
- Bardic Inspiration (bard, bonus action): another creature within 60 ft (12 squares) gets a d6 it adds to its next
  failed d20 test (game/rules/riders.py). A creature holds one such die at a time.
- Steady Aim (rogue 3, bonus action): when it has not moved this turn, advantage on its next attack roll this turn;
  its speed is 0 for the rest of the turn.

The result has the attack.resolve fields plus "feature", "fact" (the words for the DM) and, for a heal, "healed" and
"rose"; its events are ("heal", target) or ("feature", target).
"""

from game.content.model import Content
from game.rules import features, masteries, turn_cost
from game.rules.board import same_team, standing
from game.rules.dice import roll as roll_dice
from game.rules.events import Events
from game.rules.grid import distance, facing
from game.state.model import Attack, Figure, Game

INSPIRE_RANGE = 12  # squares: 60 ft


def _entry(fid: str, name: str, roll: str, aim: str, **extra) -> dict:
    found = {"id": fid, "name": name, "to_hit": 0, "damage": "", "reach": 0, "range": 0, "kind": "feature"}
    return {**found, "use": "feature", "roll": roll, "aim": aim, "feature": fid, "bonus": True, **extra}


def entries(sheet: dict) -> list[dict]:
    level = int(sheet.get("level", 1))
    out = []
    if features.has(sheet, "second-wind"):
        out.append(_entry("second-wind", "Second Wind", "heal", "self", damage=f"1d10+{level}"))
    if features.has(sheet, "action-surge"):
        out.append(_entry("action-surge", "Action Surge", "buff", "self", bonus=False, free=True))
    if features.has(sheet, "lay-on-hands"):
        out.append(_entry("lay-on-hands", "Lay on Hands", "heal", "friend", reach=1))
    if features.has(sheet, "bardic-inspiration"):
        out.append(_entry("bardic-inspiration", "Bardic Inspiration", "buff", "friend", damage="1d6", range=12))
    if features.has(sheet, "steady-aim"):
        out.append(_entry("steady-aim", "Steady Aim", "buff", "self"))
    return out


def use(game: Game, content: Content, me: Figure, target_id: str, attack: Attack, rng=None, on_event=None):
    target = game.figures.get(target_id)
    sheet = features.own(game, content, me.id)
    why = _who(me, target, target_id) or turn_cost.refusal(game, content, me, attack)
    why = why or _left(content, sheet, me, attack) or _aimed(me, target, attack)
    if why:
        return why
    result = USES[attack.feature](game, content, sheet, me, target, attack, rng, Events(on_event))
    if isinstance(result, dict) and game.fight is not None:
        game.fight.smite = {}
    return result


def _who(me: Figure, target: Figure | None, target_id: str) -> str | None:
    if not standing(me):
        return f"{me.name} cannot do that now."
    if target is None or target.status != "here" or target.zone != me.zone:
        return f"{target.name if target else target_id} is not here."
    return None


def _left(content: Content, sheet: dict, me: Figure, attack: Attack) -> str | None:
    if features.left(content, sheet, attack.feature) == 0:
        return f"{me.name} has no {attack.name} left: it comes back with a rest."
    return None


def _aimed(me: Figure, target: Figure, attack: Attack) -> str | None:
    if attack.aim == "self" and target.id != me.id:
        return f"{attack.name} is for {me.name} alone."
    if attack.aim == "friend" and target.id != me.id and not same_team(me, target):
        return f"{target.name} is not on {me.name}'s side."
    return None


def _result(me: Figure, target: Figure, attack: Attack, told: Events, fact: str, roll=None) -> dict:
    return {
        "by": me.id,
        "target": target.id,
        "attack": attack.id,
        "made": attack,
        "use": attack.use,
        "kind": attack.kind,
        "feature": attack.feature,
        "roll": {"damage": roll, "hit": True, "crit": False},
        "hit": True,
        "crit": False,
        "damage": 0,
        "adv": False,
        "dis": False,
        "fact": fact,
        "notes": [],
        "events": told.list,
    }


def _heal(game, content, me, target, attack, amount_roll, told) -> dict:
    before, rose = target.hp, target.down
    target.hp = min(target.max_hp, target.hp + amount_roll["total"])
    target.down = False
    turn_cost.pay(game, content, me, attack)
    if target.id != me.id:
        me.facing = facing(me.cell, target.cell)
    told(("heal", target.id))
    healed = target.hp - before
    fact = f"{me.name} used {attack.name}: {target.name} regained {healed} hit points."
    found = _result(me, target, attack, told, fact, amount_roll)
    return {**found, "healed": healed, "rose": rose}


def _second_wind(game, content, sheet, me, target, attack, rng, told):
    if me.hp >= me.max_hp:
        return f"{me.name} is not hurt."
    amount = roll_dice(attack.damage, rng)
    features.spend(sheet, attack.feature)
    return _heal(game, content, me, target, attack, amount, told)


def _lay_on_hands(game, content, sheet, me, target, attack, rng, told):
    if distance(me.cell, target.cell) > 1:
        return f"{target.name} must stand beside {me.name}: Lay on Hands is a touch."
    if target.hp >= target.max_hp:
        return f"{target.name} is not hurt."
    amount = min(features.left(content, sheet, attack.feature), target.max_hp - max(0, target.hp))
    features.spend(sheet, attack.feature, amount)
    flat = {"expr": str(amount), "rolls": [], "bonus": amount, "total": amount}
    return _heal(game, content, me, target, attack, flat, told)


def _inspire(game, content, sheet, me, target, attack, rng, told):
    if target.id == me.id:
        return f"Bardic Inspiration goes to another creature, not to {me.name}."
    if target.down:
        return f"{target.name} is down and cannot hear {me.name}."
    if distance(me.cell, target.cell) > INSPIRE_RANGE:
        return f"{target.name} is too far to hear {me.name} (60 ft at most)."
    if target.inspired:
        return f"{target.name} already holds a Bardic Inspiration die."
    die = int((features.entry(content, sheet, "bardic-inspiration")[0] or {}).get("die", 6))
    target.inspired = die
    features.spend(sheet, attack.feature)
    turn_cost.pay(game, content, me, attack)
    me.facing = facing(me.cell, target.cell)
    told(("feature", target.id))
    fact = f"{me.name} gave {target.name} a Bardic Inspiration die (d{die}) to add to a failed roll."
    return _result(me, target, attack, told, fact)


def _surge(game, content, sheet, me, target, attack, rng, told):
    fight = game.fight
    if fight is None:
        return "Action Surge is for a fight: outside one nobody has turns."
    if not fight.action_used:
        return f"{me.name} still has the action: use it first, then surge for another."
    fight.action_used = False
    features.spend(sheet, attack.feature)
    told(("feature", me.id))
    return _result(me, me, attack, told, f"{me.name} used Action Surge: one more action this turn.")


def _steady_aim(game, content, sheet, me, target, attack, rng, told):
    fight = game.fight
    if fight is None:
        return "Steady Aim is for a fight: outside one nobody has turns."
    if fight.moved or fight.move_left < masteries.speed_of(game, me):
        return f"{me.name} has moved this turn: Steady Aim needs standing still."
    fight.aimed = True
    fight.move_left = 0
    fight.once.append("steady-aim")  # the Speed is 0 to the end of the turn: no Dash either (game/rules/fight.py)
    turn_cost.pay(game, content, me, attack)
    told(("feature", me.id))
    return _result(me, me, attack, told, f"{me.name} took Steady Aim: advantage on the next attack this turn.")


USES = {
    "second-wind": _second_wind,
    "lay-on-hands": _lay_on_hands,
    "bardic-inspiration": _inspire,
    "action-surge": _surge,
    "steady-aim": _steady_aim,
}
