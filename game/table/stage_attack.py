"""The stagehand's attack: a blow or a spell turned into events in the order the screens play them.

The order: the turn event of a fight the blow starts; the attacker's step into reach (walk); a weapon readied from
the pack (equip), or a held two-handed weapon taking both hands (equip, the other hand's thing stowed); the roll;
the attack cue (the move of the attack's `use`); hit or miss (a heal: the heal cue); each drop; the burst of a
caught creature (or the `slain` cue of a slain one: game/rules/defeat.py); the down cue for anyone else at 0 HP; a
thrown weapon landing on the target's square (the thrower's drop, `thrown: true`), then what readying the thrown
weapon stowed back in the hands (equip). Every
rules event has its cue (CUE_OF): nothing happens without a picture (web/js/board/figures/cues.json). Each
state-changing event carries the snapshot taken the moment the rules made that change (game/rules/events.py), so
the hit and the drops still show the creature beside its pies and the burst is the first without it. A refused
attack changes nothing, a fight it started included.
"""

import copy

from game.rules import casting, defeat, fight, opening, spared
from game.rules.armed import attacks_of
from game.rules.attack import resolve
from game.rules.spells import spent_refusal
from game.table.cue_names import check_cue
from game.table.refusal import Refused, refuse_if


def attack(stage, by: str, target: str, attack_id: str | None, **cast) -> dict:
    """`cast`: a spell's `slot` and `targets` (game/rules/casting.py)."""
    me, them = stage.figure(by), stage.figure(target)
    chosen = _attack_of(me, stage.content, attack_id)
    friendly = _friendly(chosen)
    if not friendly:
        refuse_if(spared.refusal(stage.content, me, them))  # its own side, or a person the act spares
    if chosen is not None:
        refuse_if(spent_refusal(me, chosen))  # before a fight is opened (and its dice rolled)
        refuse_if(casting.slot_refusal(stage.game, stage.content, me, chosen, cast.get("slot")))
    saved, count = copy.deepcopy(stage.game), len(stage.events)
    again = False
    if stage.game.fight is None and not friendly:
        again = open_fight(stage, me, them, chosen)
    told: list[tuple] = []
    if stage.level is not None:
        stage.game.difficulty = stage.level()  # the host may have changed it while the DM was answering
    result = resolve(stage.game, stage.content, by, target, attack_id, stage.rng, _keeper(stage, told), **cast)
    if isinstance(result, str):
        stage.game = saved
        del stage.events[count:]
        raise Refused(result)
    _record(stage, result, told)
    if again:
        result["rematch"] = True
    return result


def _attack_of(me, content, attack_id: str | None):
    """The attack an id names (None: the first) among those to hand; None when there is none (the rules refuse it)."""
    ready = attacks_of(me, content)
    if attack_id is None:
        return ready[0] if ready else None
    return next((a for a in ready if a.id == attack_id), None)


def _friendly(chosen) -> bool:
    """A heal or a feature for a friend or oneself: no fight is opened, a friend is no refusal."""
    return chosen is not None and (chosen.roll == "heal" or chosen.aim in ("friend", "self"))


def open_fight(stage, me, them, chosen) -> bool:
    """Outside a fight a blow starts one with the target's group, the attacker opening. True in a rematch (the
    foes beat the party last time; asked before the start uses the record up, game/rules/fight.py rematch). A blow
    from a square the target does not notice surprises its watch and has advantage (game/rules/opening.py)."""
    if them.group:
        foes = [f.id for f in stage.game.here() if f.group == them.group]
    else:
        foes = [them.id]
    again = fight.rematch(stage.game, foes)
    unseen = opening.unseen(stage.game, stage.content, me, them, chosen)
    stage.start_fight(foes, opener=me.id, surprised=foes if unseen else ())
    if unseen:
        opening.mark(stage.game, me, them)
    return again


def _keeper(stage, told: list):
    """Keep each rules event with the snapshot of that moment."""

    def keep(event: tuple) -> None:
        told.append((event, stage.view(stage.game)))

    return keep


def record_blow(stage, result: dict, told: list) -> None:
    """The events of a blow the rules made outside an attack command (a foe's opportunity attack): `told` is its
    rules events, each with the board of its moment."""
    _record(stage, result, told)


BEFORE = ("step", "draw", "grip")  # told before the roll: the walk into reach, a weapon drawn or gripped


def _record(stage, result: dict, told: list) -> None:
    if result.get("strikes") is not None:
        from game.table import stage_spell  # it builds on this file's cues

        stage_spell.record(stage, result, told)
        return
    if result.get("feature"):
        _record_feature(stage, result, told)
        return
    for event, state in told:
        if event[0] in BEFORE:
            stage.events.append(_before(stage, result, event, state))
    stage.record("roll", False, **roll_fields(stage, result))
    stage.cue("attack", False, who=result["by"], target=result["target"], use=result["use"])
    for event, state in told:
        if event[0] == "concentration":
            _concentration(stage, event, state)
        elif event[0] == "back":
            stage.events.append(cue_of("equip", state, who=result["by"], text=_back(stage, result, event[2])))
        elif event[0] not in BEFORE:
            stage.events.append(after(result, event, state))


def _before(stage, result: dict, event: tuple, state: dict) -> dict:
    """The cue of an event told before the roll: the step into reach, a weapon drawn or gripped."""
    if event[0] == "step":
        return cue_of("walk", state, who=result["by"], path=[list(c) for c in event[1]])
    words = _drawn(stage, result) if event[0] == "draw" else _gripped(stage, result)
    return cue_of("equip", state, who=result["by"], text=words)


def _concentration(stage, event: tuple, state: dict) -> None:
    from game.table import stage_spell

    stage.events.append(stage_spell.concentration_beat(stage, event, state))


def _record_feature(stage, result: dict, told: list) -> None:
    """A class feature: its roll when it rolled (a heal), then its heal or feature cue; no attack cue."""
    if result["roll"].get("damage") is not None:
        stage.record("roll", False, **roll_fields(stage, result))
    for event, state in told:
        stage.events.append(after(result, event, state))


def _drawn(stage, result: dict) -> str:
    me = stage.game.figures[result["by"]]
    made = result["made"]
    item = made.id.removesuffix("-thrown")
    return f"{me.name} draws the {stage.content.items.get(item, {}).get('name', item)}."


def _gripped(stage, result: dict) -> str:
    me = stage.game.figures[result["by"]]
    item = result["made"].id
    return f"{me.name} takes the {stage.content.items.get(item, {}).get('name', item)} in both hands."


def _back(stage, result: dict, came: tuple) -> str:
    """The words of the things stowed for a throw coming back into the hands."""
    me = stage.game.figures[result["by"]]
    names = [stage.content.items.get(item, {}).get("name", item) for item in came]
    return f"{me.name} takes the {' and the '.join(names)} back in hand."


def cue_of(cue: str, state: dict, **fields) -> dict:
    check_cue(cue)
    return {"kind": "cue", "cue": cue, **fields, "state": state}


# The cue of each event the rules tell (game/rules/attack.py, spells.py, catch.py); "step" is the walk before.
# A thrown weapon that lands on the target's square is the thrower's drop (the prop leaves the hand).
CUE_OF = {"hit": "hit", "miss": "miss", "heal": "heal", "drop": "drop", "down": "down"}
CUE_OF |= defeat.CUES  # caught: burst; slain: slain; rested: rest (game/rules/defeat.py)
CUE_OF |= {"thrown": "drop", "draw": "equip", "grip": "equip"}  # recorded before the roll (_record)
CUE_OF |= {"back": "equip"}  # what a throw stowed, back in the hands after the weapon left: recorded in _record
CUE_OF |= {"feature": "feature", "push": "walk"}  # a feature used on a figure; a target pushed back walks its path


def after(result: dict, event: tuple, state: dict) -> dict:
    """The event of one rules event of the blow."""
    what, fid = event
    if what not in CUE_OF:
        raise ValueError(f"the rules told {what!r}, which has no cue on the board")
    if what == "push":
        return cue_of("walk", state, who=result["target"], path=[list(c) for c in fid], pushed=True)
    if what == "feature":
        made, fact = result["made"], result.get("fact", "")
        return cue_of("feature", state, who=fid, by=result["by"], feature=made.feature, name=made.name, text=fact)
    if what in ("hit", "miss"):
        extra = {"damage": result["damage"]} if what == "hit" else {}
        if what == "hit" and result.get("crit"):
            extra["crit"] = True  # a critical hit: the board draws its blow bigger (docs/weapons.md section 4)
        return cue_of(what, state, who=fid, by=result["by"], use=result["use"], **extra)
    if what == "drop":
        return cue_of("drop", state, who=result["target"], item=fid)
    if what == "thrown":
        return cue_of("drop", state, who=result["by"], item=fid, thrown=True)
    if what in defeat.CUES:
        return cue_of(defeat.CUES[what], state, who=fid, how="beat")
    if what == "heal":
        rose = bool(result.get("rose"))
        return cue_of("heal", state, who=fid, by=result["by"], amount=result["healed"], use=result["use"], rose=rose)
    return cue_of("down", state, who=fid)


def roll_fields(stage, result: dict) -> dict:
    """The roll beat of an attack (docs/contracts.md section 3): the d20 against the AC, or the damage of a spell
    that always hits, or the hp of a heal."""
    me = stage.game.figures[result["by"]]
    them = stage.game.figures[result["target"]]
    attack = result.get("made") or _made(stage, me, result["attack"])
    roll = result["roll"]
    base = {"who": me.id, "attack": attack.id, "target": them.id, "crit": result["crit"]}
    if result.get("notes"):
        base["notes"] = list(result["notes"])
    if attack.roll == "heal":
        label = f"{me.name}'s {attack.name} heals {them.name}"
        return {
            **base,
            **dice_of(roll["damage"]),
            "what": "heal",
            "label": label,
            "damage": None,
            "heal": result["healed"],
        }
    if attack.roll == "auto":
        label = f"{me.name}'s {attack.name} strikes {them.name}"
        return {**base, **dice_of(roll["damage"]), "what": "damage", "label": label, "damage": result["damage"]}
    verb = f"casts {attack.name} at" if attack.kind == "spell" else "attacks"
    return {
        **base,
        "what": "attack",
        "label": f"{me.name} {verb} {them.name}",
        "dice": roll["rolls"],
        "bonus": roll["bonus"],
        "total": roll["total"],
        "against": f"AC {roll['target_ac']}",
        "ok": result["hit"],
        "damage": result["damage"] if result["hit"] else None,
    }


def _made(stage, me, attack_id: str):
    """The attack of a result that does not carry it (a heal): among the hero's attacks to hand and its own."""
    return next(a for a in attacks_of(me, stage.content) + me.attacks if a.id == attack_id)


def dice_of(damage: dict) -> dict:
    """The roll fields of a roll with no d20: its own dice, nothing to beat, always done."""
    return {"dice": damage["rolls"], "bonus": damage["bonus"], "total": damage["total"], "against": "", "ok": True}
