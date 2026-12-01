"""The stagehand's basic moves (game/rules/moves.py): Dash, Disengage, Dodge, Hide, Help and Shove as events.

    move(stage, by, move_id, target) -> the rules result (its "fact" is the DM's), or Refused with the words

The order: Hide's Stealth roll (a `roll` beat, `what: "check"`); Shove's save (a `roll` beat, `what: "save"`, as a
spell's save beat) and the shove itself (the `attack` cue, `use: "unarmed"`), then the push (a `walk` cue with
`pushed: true`); a mark set or the movement grown is a `feature` cue (`feature` the move's id) on the figure it is
on: the hero, or the foe a Help is on. A hide that failed spent the action: the quiet `action_used` state beat.

Shove outside a fight (docs/action-panel.md section 5.5) does what a blow outside a fight does
(game/table/stage_attack.py): the same targets and refusals, the fight starts with the target's group (its `turn`
cue first), the hero acts first and the shove is its action; a fight that opens a rematch says so (`rematch`). It
makes no attack roll, so it surprises nobody and gives no Unseen edge. Every refusal the shove can know before the
fight (a hero down, no foe, not beside, too big) is given before the fight opens, so no initiative is rolled; a
refused shove changes nothing, the fight included. Every other move outside a fight is refused: "Only in a fight.".
"""

import copy

from game.rules import moves, shove, spared
from game.rules.attack import who_refusal
from game.rules.board import standing
from game.rules.grid import distance
from game.rules.sheet import ABILITY_NAMES
from game.table.refusal import Refused, refuse_if
from game.table.stage_attack import cue_of, open_fight

ROLLED = ("check", "save")  # the moves' rules events that are roll beats, not cues (Hide's Stealth, Shove's save)


def move(stage, by: str, move_id: str, target: str) -> dict:
    if stage.game.fight is None and move_id in moves.CALM:
        return _opening(stage, by, move_id, target)
    return _move(stage, by, move_id, target)


def _opening(stage, by: str, move_id: str, target: str) -> dict:
    me, them = stage.figure(by), stage.figure(target)
    refuse_if(_calm_refusal(stage.content, me, them, moves.MOVES[move_id]))
    saved, count = copy.deepcopy(stage.game), len(stage.events)
    again = open_fight(stage, me, them, None)  # no attack roll: no surprise, no Unseen edge (opening.unseen)
    try:
        result = _move(stage, by, move_id, target)
    except Refused:
        stage.game = saved
        del stage.events[count:]
        raise
    if again:
        result["rematch"] = True
    return result


def _calm_refusal(content, me, them, move) -> str | None:
    """Why a shove outside a fight is refused, asked before the fight opens (and its initiative is rolled): the
    fight's own words for a hero who is down or has no foe, the blow's for the target, then beside and size."""
    if not standing(me):
        return f"{me.name} cannot move now."
    if them.id == me.id:
        return f"{me.name} needs a foe beside them for {move.name}."
    harm = spared.refusal(content, me, them)  # its own side, or a person the act spares
    if harm:
        return harm
    why = who_refusal(me, them, me.id, them.id)
    if why:
        return why
    if distance(me.cell, them.cell) > 1:
        return f"{them.name} is not beside {me.name}."
    if shove.too_big(content, them):
        return f"{them.name} is too big to shove."
    return None


def _move(stage, by: str, move_id: str, target: str) -> dict:
    stage.figure(by)
    told: list[tuple] = []

    def keep(event: tuple) -> None:  # each event with the board of its moment (a cue shows only its own change)
        told.append((event, stage.view(stage.game)))

    result = moves.use(stage.game, stage.content, by, move_id, target, stage.rng, keep)
    if isinstance(result, str):
        raise Refused(result)
    for event, state in told:
        _record(stage, result, event, state)
    if result.get("check") and not result["check"]["success"]:
        stage.record("state", what="action_used", who=by)
    return result


def _record(stage, result: dict, event: tuple, state: dict) -> None:
    what = event[0]
    if what == "check":
        stage.record("roll", False, **_check(stage, result))
    elif what == "save":
        stage.record("roll", False, **_save(stage, result))
        stage.events.append(cue_of("attack", state, who=result["by"], target=result["target"], use="unarmed"))
    elif what == "push":
        path = [list(c) for c in event[1]]
        stage.events.append(cue_of("walk", state, who=result["target"], path=path, pushed=True))
    elif what == "feature":
        made = result["made"]
        fields = {"who": event[1], "by": result["by"], "feature": made.id, "name": made.name, "text": result["fact"]}
        stage.events.append(cue_of("feature", state, **fields))


def _check(stage, result: dict) -> dict:
    me = stage.game.figures[result["by"]]
    out = result["check"]
    roll = {
        "who": me.id,
        "what": "check",
        "attack": result["move"],
        "label": f"{me.name}: stealth (hide)",
        "dice": out["rolls"],
        "bonus": out["bonus"],
        "total": out["total"],
        "against": f"DC {out['dc']}",
        "ok": out["success"],
        "crit": False,
        "damage": None,
    }
    return {**roll, "notes": out["notes"]} if out.get("notes") else roll


def _save(stage, result: dict) -> dict:
    me = stage.game.figures[result["by"]]
    them = stage.game.figures[result["target"]]
    out = result["save"]
    roll = {
        "who": them.id,
        "by": me.id,
        "target": them.id,
        "what": "save",
        "attack": result["move"],
        "label": f"{them.name} saves against {me.name}'s shove",
        "ability": out["ability"],
        "ability_name": ABILITY_NAMES[out["ability"]],
        "dice": out["rolls"],
        "bonus": out["bonus"],
        "total": out["total"],
        "against": f"DC {out['dc']}",
        "dc": out["dc"],
        "ok": out["success"],
        "crit": False,
        "damage": None,
    }
    return {**roll, "notes": out["notes"]} if out.get("notes") else roll
