"""An attack, rolled by code: reach, range and sight, advantage, the roll, the damage and what follows from it.

Ported from the old rolls._roll order of operations and battle.ensure_reach. Only the party (heroes and friends)
and the foes attack each other: a neutral figure is nobody's foe until a fight makes it one (game/rules/fight.py).
Melee needs the target within the attack's reach; the figure whose turn it is closes in by a real path within its
movement left (spending it), or the attack is refused; a closing path that would take a hero out of a foe's reach is
refused too (walk first: game/rules/opportunity.py). A ranged attack needs range and a clear line, with
disadvantage while a foe stands beside the attacker. Pack tactics: advantage when another standing member of the
attacker's side stands beside the target. A creature that takes damage drops what its right hand holds (else its
left); at 0 HP it is caught (game/rules/catch.py). Anyone else at 0 HP (a hero, the companion, a person) is down,
knocked silly until the fight ends. Each event is told to the caller's hook the moment its change is made
(game/rules/events.py). A spell of the catalogue is cast by game/rules/casting.py; an attack entry of a made-up
board that always hits or heals, with uses a day, is game/rules/spells.py. Bless and Bane move the d20, Guiding Bolt
and Blur give advantage and disadvantage, Hunter's Mark, Divine Favor and Magic Weapon add damage
(game/rules/spell_effects.py); damage to a figure that holds Concentration asks for its save
(game/rules/concentration.py).
"""

from game.content.model import Content
from game.rules import (
    ammo,
    difficulty,
    feature_use,
    flasks,
    hand,
    masteries,
    opportunity,
    riders,
    spared,
    spell_effects,
    turn_cost,
)
from game.rules.armed import attacks_of, weapon_of, weapon_refusal
from game.rules.attack_edges import RANGED, edges
from game.rules.board import end_test, foe_squares, locked_cells, open_doors, opposed, standing
from game.rules.dice import attack_roll
from game.rules.dice import roll as roll_dice
from game.rules.events import Events
from game.rules.grid import distance, facing, line_of_sight
from game.rules.harm import hurt
from game.rules.path import route, search
from game.rules.sheets import untrained_armour
from game.rules.spells import auto_roll, heal, spend, spent_refusal
from game.rules.walk import move_along
from game.state.model import Attack, Figure, Game


def resolve(
    game: Game, content: Content, attacker_id: str, target_id: str, attack_id=None, rng=None, on_event=None, **cast
):
    """Attack `target_id` with `attack_id` (None: the attacker's first attack). Changes the state and returns
    {"by", "target", "attack", "made", "use", "kind", "roll", "hit", "crit", "damage", "adv", "dis", "notes",
    "events"}, the events in order: ("step", path), ("draw", attacker) for a weapon drawn from the pack
    (game/rules/hand.py), ("hit" | "miss", target), ("drop", ground id)..., ("caught" | "down", target), ("push",
    path) for a target pushed back, ("thrown", ground id) for a thrown weapon that now lies on the target's square,
    then ("back", attacker, (item ids)) when what was stowed for it is back in the hands; ("grip", attacker)
    before the roll for a held two-handed weapon that freed the other hand;
    each told to `on_event` right after its change is made. `notes` are what the features added, in words
    (game/rules/riders.py, masteries.py). A class feature used from the turn bar is game/rules/feature_use.py. Or a
    reason a player can read, nothing changed or told. `cast` is a spell's `slot` and `targets` (casting.py)."""
    me, target = game.figures.get(attacker_id), game.figures.get(target_id)
    attack = _attack_of(me, content, attack_id) if me is not None else None
    other = _other_use(game, content, me, target_id, attack, rng, on_event, cast)
    if other is not None:
        return other
    chosen = attack if isinstance(attack, Attack) else None
    why = who_refusal(me, target, attacker_id, target_id) or _sides(me, target, content)
    why = why or turn_cost.refusal(game, content, me, chosen)
    if why:
        return why
    if isinstance(attack, str):
        return attack
    why = spent_refusal(me, attack) or _armour_refusal(game, content, me, attack) or _ammo_refusal(me, content, attack)
    if why:
        return why
    told = Events(on_event)
    why = _reach(game, content, me, target, attack, told)
    if why:
        return why
    stowed = hand.draw(game, content, me, attack, told)
    adv, dis, notes = edges(game, content, me, target, attack) if attack.roll != "auto" else (False, False, [])
    roll = _roll(game, content, me, attack, target, rng, adv, dis)
    notes += _after_roll(game, content, me, target, attack, roll, rng, adv, dis)
    spend(me, attack)
    ammo.spend(game, content, me, attack)
    turn_cost.pay(game, content, me, attack)
    me.facing = facing(me.cell, target.cell)
    damage = roll["damage"]["total"] if roll["hit"] else masteries.graze(game, content, me, attack)
    damage, said = flasks.against(content, attack, target, damage)  # holy water burns only the tagged
    notes += said
    if roll["hit"]:
        damage, said = hurt(game, content, target, damage, told, rng, attack.type)
        notes += said
        found, path = masteries.on_hit(game, content, me, target, attack, damage)
        notes += found
        if path:
            told(("push", path))
    else:
        told(("miss", target.id))
        if damage:
            notes.append(f"Graze: {damage} damage on the miss")
            damage, said = hurt(game, content, target, damage, told, rng, attack.type)
            notes += said
    _smite_window(game, content, me, target, attack, roll)
    hand.throw(game, content, me, attack, target, told, stowed)  # what it stowed comes back
    flasks.use_up(game, content, me, attack)  # a flask breaks, hit or miss
    return {
        "by": me.id,
        "target": target.id,
        "attack": attack.id,
        "made": attack,  # the attack as it was made (a thrown dagger is no attack of the hero's any more)
        "use": attack.use,
        "kind": attack.kind,
        "roll": roll,
        "hit": roll["hit"],
        "crit": roll["crit"],
        "damage": damage,
        "adv": adv,
        "dis": dis,
        "notes": notes,
        "events": told.list,
    }


def _other_use(game, content, me, target_id, attack, rng, on_event, cast):
    """A spell of the catalogue, a class feature or a heal of a made-up board: not a blow (None: a blow)."""
    if not isinstance(attack, Attack):
        return None
    if attack.spell:
        from game.rules import casting  # casting uses this file's reach, edges and harm

        return casting.cast(game, content, me, target_id, attack, rng, on_event, **cast)
    if attack.feature:
        return feature_use.use(game, content, me, target_id, attack, rng, on_event)
    if attack.roll == "heal":
        return heal(game, content, me, target_id, attack, rng, on_event)
    return None


def _after_roll(game, content, me, target, attack, roll, rng, adv, dis) -> list[str]:
    """Bless or Bane on the d20, a held Bardic Inspiration die on a miss it can mend; then on a hit what the
    features and the spells add to the damage."""
    notes = []
    if attack.roll != "auto":
        riders.used_edges(game, me, target)
        spell_effects.used_guided(target)
        notes += mend(me, roll, attack.damage, rng)
    if roll["hit"]:
        notes += riders.damage(game, content, me, target, attack, roll, rng, adv, dis)
        notes += spell_effects.on_hit(content, me, target, attack, roll, rng)
    return notes


def mend(me: Figure, roll: dict, damage: str, rng) -> list[str]:
    """Bless and Bane move the attack roll (a natural 1 still misses, a critical still hits), then a held Bardic
    Inspiration die mends a miss it can; the damage is rolled when a miss became a hit."""
    was, notes = roll["hit"], []
    extra, said = spell_effects.d20(me, rng)
    if extra:
        roll["total"] += extra
        roll["bonus"] += extra
        roll["hit"] = roll["crit"] or (roll["natural"] != 1 and roll["total"] >= roll["target_ac"])
        notes += said
    mended = riders.inspired(me, roll, rng)
    if mended:
        notes.append(mended)
    if roll["hit"] and not was:
        roll["damage"] = roll_dice(damage, rng)
    if not roll["hit"]:
        roll["damage"] = None
    return notes


def _smite_window(game: Game, content: Content, me: Figure, target: Figure, attack: Attack, roll: dict) -> None:
    """A hit with a melee weapon or an Unarmed Strike may be followed at once by a smite (Divine Smite)."""
    fight = game.fight
    if fight is None:
        return
    item = weapon_of(attack, content)  # a Melee weapon, thrown or not (a javelin), or an Unarmed Strike
    stats = (content.items.get(item) or {}).get("stats") or {} if item else {}
    melee = attack.id == "unarmed-strike" or stats.get("kind") == "melee"
    ok = roll["hit"] and melee and me.side == "hero" and standing(target)
    fight.smite = {"target": target.id, "crit": roll["crit"]} if ok else {}


def who_refusal(me: Figure | None, target: Figure | None, attacker_id: str, target_id: str) -> str | None:
    """Why `me` cannot strike `target` at all (not standing, not here, itself, down), or None."""
    if me is None or not standing(me):
        return f"{me.name if me else attacker_id} cannot attack now."
    if target is None or target.status != "here" or target.zone != me.zone:
        return f"{target.name if target else target_id} is not here."
    if target.id == me.id:
        return f"{me.name} cannot attack themself."
    if target.down:
        return f"{target.name} is already down."
    return None


def _sides(me: Figure, target: Figure, content: Content | None = None) -> str | None:
    """Only the party and the foes fight each other; nobody harms a person the act spares (game/rules/spared.py)."""
    harm = spared.refusal(content, me, target)
    if harm:
        return harm
    if not opposed(me, target):
        return f"{target.name} is not {me.name}'s foe."
    return None


def _roll(game: Game, content: Content, me: Figure, attack: Attack, target: Figure, rng, adv, dis) -> dict:
    """A spell that always hits rolls only its damage; anything else rolls d20 + to_hit against the AC, both after
    the table's difficulty (a foe's numbers move by its level: game/rules/difficulty.py), with the hero's critical
    range and Luck (game/rules/riders.py)."""
    if attack.roll == "auto":
        return auto_roll(attack, target, rng)
    bonus = difficulty.to_hit(game, me, attack) + spell_effects.weapon_bonus(content, me, attack)
    crit_on = riders.crit_on(game, content, me, attack)
    lucky = riders.lucky(game, content, me)
    return attack_roll(bonus, attack.damage, difficulty.ac(game, target), rng, adv, dis, crit_on, lucky)


def _attack_of(me: Figure, content: Content, attack_id) -> Attack | str:
    """The attack `attack_id` names among those the figure can make now (game/rules/armed.py; None: the first)."""
    ready = attacks_of(me, content)
    if not ready:
        return f"{me.name} has no way to attack."
    if attack_id is None:
        return ready[0]
    found = next((a for a in ready if a.id == attack_id), None)
    return found or weapon_refusal(me, content, attack_id) or f"{me.name} has no attack called {attack_id}."


def _ranged_reach(zone, doors, me: Figure, target: Figure, attack: Attack, gap: int) -> str | None:
    reach = attack.range or attack.reach
    if gap > reach:
        return f"{target.name} is out of range of the {attack.name} ({gap} squares)."
    if not line_of_sight(zone, me.cell, target.cell, doors):
        return f"{me.name} cannot see {target.name} from there."
    return None


def _reach(game: Game, content: Content, me: Figure, target: Figure, attack: Attack, told: Events) -> str | None:
    """None when the attack can be made (closing in first if it must and may); else why not."""
    zone = content.zones[me.zone]
    doors = open_doors(game, zone.id)
    gap = distance(me.cell, target.cell)
    if attack.kind in RANGED:
        return _ranged_reach(zone, doors, me, target, attack, gap)
    if gap <= attack.reach and line_of_sight(zone, me.cell, target.cell, doors):
        return None
    fight = game.fight
    blocked = f"{me.name} cannot see {target.name} from there."
    if fight is None or fight.current != me.id:
        return blocked if gap <= attack.reach else f"{target.name} is out of reach."
    steps = _closing(game, zone, me, target, attack.reach, fight.move_left)
    if steps is None:
        return blocked if gap <= attack.reach else f"{target.name} is too far to reach this turn."
    provoking = opportunity.provoked(game, content, me, steps)
    if provoking:  # a walk of its own draws the strike (game/rules/fight.py step); a blow never walks into one
        foe = provoking[0][1].name
        return f"Walking to {target.name} takes {me.name} out of {foe}'s reach: walk first, or Disengage."
    cost = _cost(zone, steps)
    move_along(game, zone, me, steps)
    fight.move_left -= cost
    if len(steps) > 1:
        fight.moved = True
    told(("step", steps))
    return None


def _closing(game: Game, zone, me: Figure, target: Figure, reach: int, budget: int):
    """The cheapest route within `budget` to a square within `reach` of the target (the straightest on a tie)."""
    cost, came = search(zone, me.cell, budget, foe_squares(game, me), locked_cells(game, zone))
    ok = end_test(game, zone, me.id)
    doors = open_doors(game, zone.id)
    spots = [
        c for c in cost if ok(c) and distance(c, target.cell) <= reach and line_of_sight(zone, c, target.cell, doors)
    ]
    if not spots:
        return None
    start = me.cell
    best = min(spots, key=lambda c: (cost[c], abs(c[0] - start[0]) + abs(c[1] - start[1]), c[1], c[0]))
    return route(came, start, best)


def _cost(zone, steps) -> int:
    return sum(2 if zone.rough(c) else 1 for c in steps[1:])


def _ammo_refusal(me: Figure, content: Content, attack: Attack) -> str | None:
    weapon = weapon_of(attack, content) if me.side == "hero" else None
    return ammo.missing(me, content, weapon) if weapon else None


def _armour_refusal(game: Game, content: Content, me: Figure, attack: Attack) -> str | None:
    """No spells in armour the hero is not trained in (SRD 5.2.1, Armor Training)."""
    if attack.kind != "spell" or not untrained_armour(game, content, me):
        return None
    worn = content.items.get(me.wears["body"].item, {}).get("name", me.wears["body"].item)
    return f"{me.name} is not trained in the {worn}: no spells while wearing it."
