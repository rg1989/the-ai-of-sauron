"""Casting a spell of the catalogue (content/rules/spells.json) by the SRD 5.2.1: who, at whom, with which slot.

    cast(game, content, me, target_id, attack, rng, on_event, slot=None, targets=None) -> result | reason

The checks, in order, before anything changes: the caster stands; the target is here and of the side the spell is
for (a foe for harm, the caster or a friend for help); it is the caster's turn and the action or bonus action is
free; no armour the caster is not trained in; the slot: a cantrip needs none, a spell takes a cast with no slot
when one is left (Paladin's Smite, Favored Enemy, Magic Initiate, a species' spell) and no `slot` was asked, else
the lowest slot that can cast it, or `slot` (a higher level, with the gain the spell says); one spell slot a turn;
a smite only right after a melee weapon hit; range and sight (a touch spell closes in on the caster's turn, as a
melee blow does). Then a hero's own focus (its file's `focus`: the wizards' quarterstaff) in the pack is readied
(game/rules/hand.py), but not for a spell on a held weapon (Magic Weapon: the hands stay as they are); the slot is
spent, Concentration begins (the one held before ends), and the spell does what it does
(game/rules/spell_strikes.py); a hidden caster is hidden no more. Hunter's Mark cast again while its mark
is down moves it: a bonus action, no slot.

A sphere (`area`) reaches every creature within that many squares of the target's square, the party too; one that
is neither friend nor foe is never caught (the cast is refused). A spell for several (`targets` in the catalogue:
Bless, Bane, Aid) reaches the figures in `targets` when they are sent, else the target and the nearest others it
may reach. Rays and darts go round the `targets` sent, else all at the target.

A cone or a cube (`shape`: Burning Hands, Thunderwave) starts at the caster and points at the target; it catches
every creature in it the caster can see (game/rules/shape_reach.py, docs/heroes.md section 8).

The result has the attack.resolve fields plus "spell", "slot" (the level spent, 0: none), "free" (a cast with no
slot), "strikes" (spell_strikes.py) and "fact" (the words for the DM); a cone or a cube also "area", its squares.
"""

from dataclasses import dataclass, field, replace

from game.content.model import Content
from game.rules import attack as blows
from game.rules import (
    concentration,
    defeat,
    features,
    hand,
    marks,
    spell_effects,
    spell_strikes,
    spell_targets,
    spell_words,
    spellbook,
    turn_cost,
    weapons,
)
from game.rules.board import same_team, standing
from game.rules.events import Events
from game.rules.grid import distance, facing
from game.rules.spell_entries import aim_of
from game.state.model import Attack, Figure, Game


@dataclass
class Cast:
    game: Game
    me: Figure
    attack: Attack
    sid: str
    entry: dict
    sheet: dict
    ability: str
    dc: int
    rng: object = None
    slot: int = 0
    free: bool = False
    reached: list = field(default_factory=list)
    area: list = field(default_factory=list)  # a cone's or a cube's squares (game/rules/shape_reach.py)
    strikes: list = field(default_factory=list)

    @property
    def variant(self) -> Attack:
        """The spell as the attack rules read it: a touch spell is a melee spell attack."""
        if self.entry.get("range") == "touch":
            return replace(self.attack, kind="melee", reach=1, range=0)
        return self.attack

    def reach_around(self, centre: Figure, radius: int) -> list[Figure]:
        here = [f for f in self.game.figures.values() if f.zone == centre.zone and f.status == "here"]
        return [f for f in here if not f.down and distance(f.cell, centre.cell) <= radius]

    def weapon_of(self, target: Figure, content: Content) -> str:
        held = [target.holds.get(h) for h in ("right", "left")]
        return next((h.item for h in held if h is not None and h.item and weapons.is_weapon(content, h.item)), "")


def _ability(content: Content, sheet: dict, sid: str) -> str:
    known = next((k for k in spellbook.known(content, sheet) if k.id == sid), None)
    return known.ability if known else (spellbook.ability_of(content, sheet) or "int")


def cast(game, content, me, target_id, attack, rng=None, on_event=None, slot=None, targets=None):
    job = _job(game, content, me, attack, rng)
    entry = job.entry
    target = game.figures.get(target_id)
    why = (
        _who(me, target, target_id) or _aim(me, target, entry, content) or turn_cost.refusal(game, content, me, attack)
    )
    why = why or blows._armour_refusal(game, content, me, attack) or _smite_refusal(game, me, target, entry)
    moving = _moves_mark(game, me, attack.spell)
    why = why or (None if moving else _pick_slot(game, content, job, slot))
    why = why or spell_targets.reached(game, content, job, target, targets)
    if why:
        return why
    told = Events(on_event)
    why = _close_in(game, content, job, target, told)
    if why:
        return why
    if (entry.get("effect") or {}).get("kind") != "weapon":  # Magic Weapon: on the weapon held, hands kept
        hand.ready_focus(game, content, me, told)  # the staff back in the hand, before the cast's own events
    _pay(game, content, job, moving)
    if game.fight is not None and not entry.get("smite"):
        game.fight.smite = {}
    if entry.get("concentration") and not moving:
        concentration.begin(game, content, me, attack.spell)
    if moving:
        spell_effects.end_spell(game, content, me.id, attack.spell)
        me.concentrating = attack.spell
    if target.id != me.id:
        me.facing = facing(me.cell, target.cell)
    strikes = spell_strikes.run(game, content, job, told)
    marks.reveal(game, me.id)  # casting a spell ends Hidden (SRD 5.2.1)
    return _result(game, job, target, strikes, told, defeat.mode(content), defeat.own_words(content))


def slot_refusal(game: Game, content: Content, me: Figure, attack: Attack, slot=None) -> str | None:
    """Why no slot (and no cast with no slot) can cast the spell now, asked before a fight is opened for it."""
    if not attack.spell or _moves_mark(game, me, attack.spell):
        return None
    job = _job(game, content, me, attack)
    return _pick_slot(game, content, job, slot)


def _job(game: Game, content: Content, me: Figure, attack: Attack, rng=None) -> Cast:
    entry = spellbook.spell(content, attack.spell)
    sheet = features.own(game, content, me.id) if me.side == "hero" else {}
    ability = _ability(content, sheet, attack.spell) if sheet else "int"
    dc = spellbook.dc(sheet, ability) if sheet else 10
    return Cast(game, me, attack, attack.spell, entry, sheet, ability, dc, rng)


def _who(me: Figure, target: Figure | None, target_id: str) -> str | None:
    if not standing(me):
        return f"{me.name} cannot cast now."
    if target is None or target.status != "here" or target.zone != me.zone:
        return f"{target.name if target else target_id} is not here."
    return None


def _aim(me: Figure, target: Figure, entry: dict, content: Content | None = None) -> str | None:
    aim, name = aim_of(entry), entry.get("name", "the spell")
    if entry.get("smite"):
        return None
    if aim == "self" and target.id != me.id:
        return f"{name} is cast on {me.name} alone."
    if aim == "friend" and target.id != me.id and not same_team(me, target):
        return f"{target.name} is not on {me.name}'s side."
    if aim == "foe":
        if target.id == me.id:
            return f"{me.name} cannot cast {name} at themself."
        if target.down:
            return f"{target.name} is already down."
        return blows._sides(me, target, content)
    if entry.get("roll") == "heal" and target.hp >= target.max_hp:
        return f"{target.name} is not hurt."
    return None


def _smite_refusal(game: Game, me: Figure, target: Figure, entry: dict) -> str | None:
    if not entry.get("smite"):
        return None
    hit = game.fight.smite if game.fight is not None else {}
    if not hit or hit.get("target") != target.id or game.fight.current != me.id or not standing(target):
        return f"{entry['name']} comes right after a melee weapon hit on {target.name}."
    return None


def _moves_mark(game: Game, me: Figure, sid: str) -> bool:
    """Hunter's Mark held while no standing creature carries the mark: casting it again moves it."""
    if sid != "hunters-mark" or me.concentrating != sid:
        return False
    marked = [f for f in game.figures.values() if any(_my_mark(me, e) for e in f.effects)]
    return not any(standing(f) and f.status == "here" for f in marked)


def _my_mark(me: Figure, effect: dict) -> bool:
    return effect.get("by") == me.id and effect.get("kind") == "mark"


def _pick_slot(game: Game, content: Content, job: Cast, asked) -> str | None:
    level = int(job.entry.get("level", 0))
    if level == 0:
        return None
    if asked is None and spellbook.free_left(content, job.sheet, job.sid) > 0:
        job.slot, job.free = level, True
        return None
    left = spellbook.slots_left(content, job.sheet)
    if asked is not None:
        asked = int(asked)
        if asked < level:
            return f"{job.entry['name']} needs a slot of level {level} or more."
        if not left.get(asked):
            return f"{job.me.name} has no level {asked} spell slot left."
        job.slot = asked
    else:
        job.slot = next((lv for lv in sorted(left) if lv >= level and left[lv] > 0), 0)
        if not job.slot:
            return f"{job.me.name} has no spell slot left for {job.entry['name']}: slots come back with a long rest."
    if game.fight is not None and game.fight.slotted:
        return f"{job.me.name} has already cast a spell with a spell slot this turn."
    return None


def _pay(game: Game, content: Content, job: Cast, moving: bool) -> None:
    if job.free:
        spellbook.spend_free(job.sheet, job.sid)
    elif job.slot and not moving:
        spellbook.spend_slot(job.sheet, job.slot)
        if game.fight is not None:
            game.fight.slotted = True
    turn_cost.pay(game, content, job.me, job.attack)


def _close_in(game: Game, content: Content, job: Cast, target: Figure, told: Events) -> str | None:
    """A touch spell on another figure closes in on the caster's turn, as a melee blow does."""
    if job.entry.get("range") != "touch" or target.id == job.me.id:
        return None
    touch = replace(job.attack, kind="melee", reach=1, range=0)
    return blows._reach(game, content, job.me, target, touch, told)


def _result(game: Game, job: Cast, target: Figure, strikes: list[dict], told: Events, mode: str, owns: dict) -> dict:
    hits = [s for s in strikes if s["hit"] and s["what"] != "buff"]
    healed = sum(s["healed"] for s in strikes)
    area = {"area": [list(c) for c in job.area]} if job.entry.get("shape") else {}
    return {
        **area,
        "by": job.me.id,
        "target": target.id,
        "attack": job.sid,
        "made": job.attack,
        "use": "spell",
        "kind": "spell",
        "spell": job.sid,
        "slot": 0 if job.free else job.slot,
        "free": job.free,
        "roll": strikes[0]["roll"] if strikes and strikes[0]["roll"] else {},
        "strikes": strikes,
        "hit": bool(hits),
        "crit": any(s["crit"] for s in strikes),
        "damage": sum(s["damage"] for s in strikes),
        "healed": healed,
        "rose": any(s["rose"] for s in strikes),
        "adv": False,
        "dis": False,
        "notes": [n for s in strikes for n in s["notes"]],
        "fact": spell_words.fact(game, job, strikes, told, mode, owns),
        "events": told.list,
    }
