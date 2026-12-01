"""The basic moves of a hero's turn in a fight, by the SRD 5.2.1: Dash, Disengage, Dodge, Hide, Help and Shove, each
for the action; a rogue's Cunning Action does Dash, Disengage and Hide for the bonus action.

    offered(sheet) -> [Move]                                 the moves a hero has (the Cunning three for a rogue)
    use(game, content, hero_id, move_id, target_id, rng, on_event) -> result | reason

- Dash: the movement left grows by the hero's speed this turn (nothing to add after Steady Aim: speed 0).
- Disengage: the hero's walk provokes no opportunity attack for the rest of the turn (game/rules/opportunity.py).
- Dodge: until the start of its next turn, attack rolls against it have disadvantage, its Dexterity saves advantage.
- Hide: only while no standing foe can see it; Dexterity (Stealth) against DC 15; on a success Hidden (hide.py).
- Help: a foe within 1 square: the next attack roll an ally of the helper makes against it has advantage, until the
  start of the helper's next turn.
- Shove: a foe within 1 square saves or is pushed 1 square away (game/rules/shove.py).
The marks live in the Fight (game/rules/marks.py). The result has "by", "target" (the hero itself for a move aimed
at itself), "attack" and "move" (the move's id), "made" (an Attack naming it), "use", "fact" (the words for the DM),
"check" (Hide's roll) or "save" (Shove's), and "events" told in order: ("check", hero) or ("save", foe) after the
roll, ("feature", figure) when a mark is set or the movement grows, ("push", path) for a shoved foe.
"""

from dataclasses import dataclass

from game.content.model import Content
from game.rules import features, hide, marks, masteries, shove, spared, turn_cost
from game.rules.board import opposed, standing
from game.rules.events import Events
from game.rules.grid import distance, facing
from game.state.model import Attack, Figure, Game


@dataclass(frozen=True)
class Move:
    id: str
    name: str
    does: str  # dash | disengage | dodge | hide | help | shove
    bonus: bool = False
    aim: str = "self"  # self | foe


BASIC = (
    Move("dash", "Dash", "dash"),
    Move("disengage", "Disengage", "disengage"),
    Move("dodge", "Dodge", "dodge"),
    Move("hide", "Hide", "hide"),
    Move("help", "Help", "help", aim="foe"),
    Move("shove", "Shove", "shove", aim="foe"),
)
CUNNING = tuple(
    Move(f"cunning-{does}", f"Cunning Action: {does.title()}", does, bonus=True)
    for does in ("dash", "disengage", "hide")
)
MOVES = {move.id: move for move in BASIC + CUNNING}
CALM = frozenset({"shove"})  # works outside a fight too: it opens one, as a blow does (game/table/stage_turn_moves.py)


def offered(sheet: dict) -> list[Move]:
    return list(BASIC) + (list(CUNNING) if features.has(sheet, "cunning-action") else [])


def made(move: Move) -> Attack:
    """The move as an attack entry: what the turn costs (game/rules/turn_cost.py) and the telling read."""
    use = "unarmed" if move.does == "shove" else "feature"
    reach = 1 if move.aim == "foe" else 0
    return Attack(id=move.id, name=move.name, to_hit=0, damage="", reach=reach, kind="move", use=use, bonus=move.bonus)


def use(game: Game, content: Content, hero_id: str, move_id: str, target_id: str, rng=None, on_event=None):
    me = game.figures.get(hero_id)
    move = MOVES.get(move_id)
    if game.fight is None:
        return "Only in a fight."
    if me is None or not standing(me):
        return f"{me.name if me else hero_id} cannot move now."
    if move is None:
        return f"{me.name} has no move called {move_id}."
    sheet = game.sheets.get(me.id) or content.heroes.get(me.id) or {}
    if move.bonus and not features.has(sheet, "cunning-action"):
        return f"{me.name} has no Cunning Action."
    attack = made(move)
    target = me if move.aim == "self" else game.figures.get(target_id)
    why = turn_cost.refusal(game, content, me, attack) or _aimed(me, target, target_id, content)
    why = why or _refusal(game, content, me, move, target)
    if why:
        return why
    told = Events(on_event)
    turn_cost.pay(game, content, me, attack)  # spent first: every event of the move shows it spent
    game.fight.smite = {}
    result = DOINGS[move.does](game, content, me, target, rng, told)
    found = {"by": me.id, "target": target.id, "attack": move.id, "move": move.id, "made": attack, "use": attack.use}
    return {**found, **result, "events": told.list}


def _aimed(me: Figure, target: Figure | None, target_id: str, content: Content | None = None) -> str | None:
    if target is None or target.status != "here" or target.zone != me.zone:
        return f"{target.name if target else target_id} is not here."
    if target.id == me.id:
        return None
    if spared.sentence(content, target):  # a person the act spares (game/rules/spared.py)
        return spared.sentence(content, target)
    if not opposed(me, target) or not standing(target):
        return f"{target.name} is not {me.name}'s foe."
    if distance(me.cell, target.cell) > 1:
        return f"{target.name} is not beside {me.name}."
    return None


def _refusal(game: Game, content: Content, me: Figure, move: Move, target: Figure) -> str | None:
    if move.does == "dash":
        if "steady-aim" in game.fight.once:
            return f"Steady Aim holds {me.name} still this turn: a Dash adds nothing."
        if masteries.speed_of(game, me) <= 0:
            return f"{me.name} has no speed left to dash this turn."
    if move.does == "hide":
        return hide.refusal(game, content, me)
    if move.does == "shove" and shove.too_big(content, target):
        return f"{target.name} is too big to shove."
    if move.aim == "foe" and target.id == me.id:
        return f"{me.name} needs a foe beside them for {move.name}."
    return None


def _dash(game, content, me, target, rng, told) -> dict:
    gain = masteries.speed_of(game, me)
    game.fight.move_left += gain
    told(("feature", me.id))
    return {"fact": f"{me.name} dashes: {gain} more squares this turn."}


def _disengage(game, content, me, target, rng, told) -> dict:
    if me.id not in game.fight.disengaged:
        game.fight.disengaged.append(me.id)
    told(("feature", me.id))
    return {"fact": f"{me.name} disengages: walking away provokes no free swing this turn."}


def _dodge(game, content, me, target, rng, told) -> dict:
    if me.id not in game.fight.dodging:
        game.fight.dodging.append(me.id)
    told(("feature", me.id))
    return {"fact": f"{me.name} dodges: attacks on {me.name} have disadvantage until {me.name}'s next turn."}


def _help(game, content, me, target, rng, told) -> dict:
    game.fight.helped[target.id] = me.id
    me.facing = facing(me.cell, target.cell)
    told(("feature", target.id))
    return {"fact": f"{me.name} helps against {target.name}: an ally's next attack on {target.name} has advantage."}


def _hide(game, content, me, target, rng, told) -> dict:
    check = hide.stealth(game, content, me, rng)
    told(("check", me.id))
    if not check["success"]:
        return {"check": check, "fact": f"{me.name} tries to hide, but is easy to spot."}
    if me.id not in game.fight.hidden:
        game.fight.hidden.append(me.id)
    told(("feature", me.id))
    return {"check": check, "fact": f"{me.name} hides out of sight: the foes lose track of {me.name}."}


def _shove(game, content, me, target, rng, told) -> dict:
    me.facing = facing(me.cell, target.cell)
    marks.reveal(game, me.id)
    save = shove.save(game, content, me, target, rng)
    told(("save", target.id))
    if save["success"]:
        return {"save": save, "fact": f"{me.name} tries to shove {target.name}, who stands firm."}
    path = shove.push(game, content, me, target)
    if path is None:
        return {"save": save, "fact": f"{me.name} shoves {target.name}, who has nowhere to go and stays put."}
    told(("push", path))
    return {"save": save, "fact": f"{me.name} shoves {target.name} a step back."}


DOINGS = {
    "dash": _dash,
    "disengage": _disengage,
    "dodge": _dodge,
    "hide": _hide,
    "help": _help,
    "shove": _shove,
}
