"""The stagehand's steal (docs/action-panel.md section 5.2): a hero lifts one thing off a figure that is no hero.

    steal(stage, who, target, item=None) -> {"ok", "item", "name", "by", "target", "result", "fact"}
    takeable(stage, fig) -> item ids, in order: its pack, its stock (one of it), a held thing (no weapon, no shield)
    passive(fig) -> its passive Perception: 10 + its Wisdom (Perception) bonus, NO_PASSIVE with no such number

Only outside a fight, on a figure standing here; a hero farther than REACH walks up beside it first (refused when
the walk cannot bring it there). Nothing to take, or no such thing: refused before any roll. The roll is the hero's
Dexterity (Sleight of Hand) check (game/table/stage_check.py: the roll beat) against the passive Perception. A
success moves the thing into the hero's pack with the give cue (game/table/stage_things.py); a failure moves
nothing. `result` is the roll's RESULT text; `fact` says what really happened, for the DM.
A refusal changes nothing and rolls no die.
"""

from game.rules import checks, spared, weapons
from game.rules.grid import distance
from game.rules.stock import in_stock
from game.table import stage_check, stage_things
from game.table.refusal import Refused, refuse_if

REACH = 1
NO_PASSIVE = 15
SKILL = "sleight_of_hand"


def steal(stage, who: str, target: str, item: str | None = None) -> dict:
    thief = stage.figure(who)
    mark = stage.figure(target)
    _may_steal(stage, thief, mark)
    thing = _thing(stage, mark, item)
    _walk_up(stage, thief, mark)
    ok, result = stage_check.rolled(stage, thief.id, SKILL, passive(mark), f"steal from {mark.name}")
    name = stage.content.items.get(thing, {}).get("name", thing)
    if ok:
        stage_things.give(stage, thing, mark.id, thief.id, stolen=True)
        fact = f"{thief.name} steals the {name} from {mark.name}, unnoticed: it is in {thief.name}'s pack now."
    else:
        fact = f"{mark.name} catches {thief.name} with a hand reaching for the {name}: nothing was taken."
    return {"ok": ok, "item": thing, "name": name, "by": thief.id, "target": mark.id, "result": result, "fact": fact}


def _may_steal(stage, thief, mark) -> None:
    if thief.side != "hero":
        raise Refused("Only a hero steals.")
    if stage.game.fight is not None:
        raise Refused("Not in a fight.")
    if thief.down:
        raise Refused(f"{thief.name} is down.")
    if mark.side == "hero":
        raise Refused(f"{thief.name} cannot steal from {mark.name}, a hero of the party.")
    refuse_if(spared.sentence(stage.content, mark) or None)  # a person the act spares
    if mark.down:
        raise Refused(f"{mark.name} is down.")


def _thing(stage, mark, item: str | None) -> str:
    found = takeable(stage, mark)
    if not found:
        raise Refused(f"{mark.name} carries nothing to steal.")
    if item is None:
        return found[0]
    if item not in found:
        raise Refused(f"{mark.name} has no {item} to steal: there is {', '.join(found)}.")
    return item


def takeable(stage, fig) -> list[str]:
    packed = [held.item for held in fig.pack]
    person = stage.content.act.people.get(fig.id)
    stock = in_stock(stage.game, stage.content, person) if person else []  # a counted stock: while one is left
    held = [h.item for h in fig.holds.values() if not _armed(stage.content, h.item)]
    return list(dict.fromkeys(packed + stock + held))


def _armed(content, item: str) -> bool:
    stats = (content.items.get(item) or {}).get("stats") or {}
    return weapons.is_weapon(content, item) or stats.get("cat") == "shield"


def passive(fig) -> int:
    known = {checks.stat_key(key) for key in fig.checks}
    if "perception" in known or "wis" in known:
        return 10 + checks.bonus_of(fig, "perception")
    return NO_PASSIVE


def _walk_up(stage, thief, mark) -> None:
    """Outside a fight a hero farther away walks up beside the figure first, on a trial kept only when it got there."""
    if distance(thief.cell, mark.cell) <= REACH:
        return
    trial = stage.fork()
    try:
        trial.walk(thief.id, mark.id)
    except Refused:
        trial = None
    if trial is None or distance(trial.game.figures[thief.id].cell, mark.cell) > REACH:
        raise Refused(f"{thief.name} is too far from {mark.name} to steal anything.")
    stage.adopt(trial)
