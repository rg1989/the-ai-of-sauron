"""The stagehand's spell: a cast of the catalogue (game/rules/casting.py) turned into beats, in the order they
happened (docs/contracts.md section 3).

The order: a touch spell's step into reach (walk); a hero's focus readied from the pack (equip, game/rules/hand.py
ready_focus); for each strike its roll beat (an attack roll against the AC, a
save against the spell save DC, the damage of a sure hit, the hit points of a heal), after the first one the cast
(the `attack` cue, use "spell", with `area` for a cone or a cube); then what followed from that strike: hit or miss,
each drop, a catch, a fall, a heal; a figure a spell pushes walks its path (`walk`, `pushed: true`), after every
save; a spell that lasts lands as a `feature` cue (its `feature` is the spell's id). A figure that holds
Concentration and is hurt makes its Constitution save: a roll beat of its own, with the state when it lost it.

    record(stage, result, told)        told: [(event, snapshot)] as the rules told them
    roll_of(stage, result, strike) -> the roll beat's fields
    concentration_roll(stage, fid, out) -> the roll beat's fields
    cast_args(args) -> {"slot"?, "targets"?}   the attack command's spell fields
"""

from game.rules.board import same_team
from game.rules.hand import focus_of
from game.rules.spellbook import spell
from game.table import stage_attack
from game.table.errors import BAD_INPUT
from game.table.errors import Refused as Said

ROLLED = ("strike", "concentration")  # rules events that are roll beats, not cues


def _cast_cue(stage, result: dict, target: str) -> None:
    """The cast: the attack cue, with the squares a cone or a cube covered (`area`)."""
    area = {"area": result["area"]} if "area" in result else {}
    stage.cue("attack", False, who=result["by"], target=target, use="spell", **area)


def record(stage, result: dict, told: list) -> None:
    cast, strike = False, None
    for event, state in told:
        what = event[0]
        if what == "step":
            stage.events.append(stage_attack.cue_of("walk", state, who=result["by"], path=[list(c) for c in event[1]]))
        elif what == "draw":
            stage.events.append(stage_attack.cue_of("equip", state, who=result["by"], text=_focus_drawn(stage, result)))
        elif what == "strike":
            strike = result["strikes"][event[1]]
            if strike["what"] != "buff":
                stage.record("roll", False, **roll_of(stage, result, strike))
            if not cast:
                _cast_cue(stage, result, strike["target"])
                cast = True
        elif what == "concentration":
            stage.events.append(concentration_beat(stage, event, state))
        else:
            if not cast:
                _cast_cue(stage, result, result["target"] if what == "push" else event[1])
                cast = True
            stage.events.append(_after(stage, result, strike, event, state))


def _focus_drawn(stage, result: dict) -> str:
    me = stage.game.figures[result["by"]]
    items = stage.content.items
    focus = focus_of(stage.content, me)
    name = items.get(focus, {}).get("name", focus) if focus else "staff"
    return f"{me.name} draws the {name}."


def _after(stage, result: dict, strike: dict | None, event: tuple, state: dict) -> dict:
    what, fid = event[0], event[1]
    if what == "push":  # Thunderwave: ("push", path, who)
        return stage_attack.cue_of("walk", state, who=event[2], path=[list(c) for c in fid], pushed=True)
    if what == "hit":
        damage = strike["damage"] if strike else result["damage"]
        return stage_attack.cue_of("hit", state, who=fid, by=result["by"], use="spell", damage=damage)
    if what == "miss":
        return stage_attack.cue_of("miss", state, who=fid, by=result["by"], use="spell")
    if what == "heal":
        rose = bool(strike and strike["rose"])
        healed = strike["healed"] if strike else result["healed"]
        return stage_attack.cue_of("heal", state, who=fid, by=result["by"], amount=healed, use="spell", rose=rose)
    if what == "feature":
        entry = spell(stage.content, result["spell"])
        name = entry.get("name", result["spell"])
        caster = stage.game.figures[result["by"]].name
        text = (
            f"{caster} cast {name}."
            if fid == result["by"]
            else f"{caster} cast {name} on {stage.game.figures[fid].name}."
        )
        return stage_attack.cue_of(
            "feature", state, who=fid, by=result["by"], feature=result["spell"], name=name, text=text
        )
    return stage_attack.after(result, event, state)


def roll_of(stage, result: dict, strike: dict) -> dict:
    me = stage.game.figures[result["by"]]
    them = stage.game.figures[strike["target"]]
    name = result["made"].name  # as the attack entry names it ("fire bolt"), as every roll label does
    roll = strike["roll"]
    base = {"who": me.id, "attack": result["spell"], "target": them.id, "crit": strike["crit"]}
    if strike["notes"]:
        base["notes"] = list(strike["notes"])
    if result.get("slot"):
        base["slot"] = result["slot"]
    if strike["what"] == "attack":
        fields = {"what": "attack", "label": f"{me.name} casts {name} at {them.name}", "dice": roll["rolls"]}
        fields |= {"bonus": roll["bonus"], "total": roll["total"], "against": f"AC {roll['target_ac']}"}
        return {**base, **fields, "ok": strike["hit"], "damage": strike["damage"] if strike["damage"] else None}
    if strike["what"] == "save":
        return {**base, **_save(me, them, name, roll, strike)}
    dice = stage_attack.dice_of(roll["damage"])
    if strike["what"] == "heal":
        label = f"{me.name}'s {name} heals {them.name}"
        return {**base, **dice, "what": "heal", "label": label, "damage": None, "heal": strike["healed"]}
    label = f"{me.name}'s {name} strikes {them.name}"
    return {**base, **dice, "what": "damage", "label": label, "damage": strike["damage"]}


ABILITY_NAMES = {"str": "Strength", "dex": "Dexterity", "con": "Constitution"}
ABILITY_NAMES |= {"int": "Intelligence", "wis": "Wisdom", "cha": "Charisma"}


def _save(me, them, name: str, roll: dict, strike: dict) -> dict:
    """Who saves (`who`), against whose spell (`by`), the ability, the total, the DC, saved or not, the damage."""
    label = f"{them.name} saves against {me.name}'s {name}"
    return {
        "who": them.id,
        "by": me.id,
        "what": "save",
        "label": label,
        "ability": roll["ability"],
        "ability_name": ABILITY_NAMES[roll["ability"]],
        "dice": roll["rolls"],
        "bonus": roll["bonus"],
        "total": roll["total"],
        "against": f"DC {roll['dc']}",
        "dc": roll["dc"],
        "ok": strike["saved"],
        "damage": strike["damage"] if strike.get("dice") is not None else None,
        "half": strike["half"],
        **({"friendly": True} if same_team(me, them) else {}),  # a friend caught in a cone: its save is good news
    }


def concentration_beat(stage, event: tuple, state: dict) -> dict:
    """Concentration save roll beat, carrying the mid-event `state` when concentration was lost."""
    beat = {"kind": "roll", **concentration_roll(stage, event[1], event[2])}
    if not event[2]["kept"]:
        beat["state"] = state
    return beat


def concentration_roll(stage, fid: str, out: dict) -> dict:
    fig = stage.game.figures[fid]
    name = spell(stage.content, out["spell"]).get("name", out["spell"])
    verb = "keeps" if out["kept"] else "loses"
    fields = {
        "who": fid,
        "what": "save",
        "label": f"{fig.name} {verb} Concentration on {name}",
        "ability": "con",
        "ability_name": "Constitution",
        "dice": out["rolls"],
        "bonus": out["bonus"],
        "total": out["total"],
        "against": f"DC {out['dc']}",
        "dc": out["dc"],
        "ok": out["kept"],
        "crit": False,
        "damage": None,
        "concentration": out["spell"],
    }
    if out.get("notes"):
        fields["notes"] = list(out["notes"])
    return fields


def cast_args(args: dict) -> dict:
    """A command's spell fields: `slot` (a higher level, an integer) and `targets` (the figures a spell for several
    reaches); a bad one is refused as bad input."""
    cast = {}
    if args.get("slot") is not None:
        if not isinstance(args["slot"], int) or isinstance(args["slot"], bool):
            raise Said(BAD_INPUT, "A slot is a spell level: choose 1, 2 or higher.")
        cast["slot"] = args["slot"]
    if args.get("targets") is not None:
        if not isinstance(args["targets"], list):
            raise Said(BAD_INPUT, "Choose who the spell is for.")
        cast["targets"] = [str(t) for t in args["targets"]]
    return cast
