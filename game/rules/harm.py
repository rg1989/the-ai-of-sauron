"""Damage dealt to a figure and what follows from it (moved out of game/rules/attack.py).

    hurt(game, content, target, damage, told, rng=None, dtype="") -> (damage taken, notes)

The damage type first meets the target's Immunity or Resistance (game/rules/resist.py). Damage may be 0, never
below 0 (SRD 5.2.1, Damage Rolls): a hit for 0 is still a hit (its cue plays) and says "no damage". A creature that
takes damage drops what its right hand holds (else its left); at 0 it is caught (game/rules/catch.py). Anyone else
at 0 is down (a hero's Relentless Endurance holds it at 1) and loses its Concentration; one still up that holds
Concentration makes its save.
"""

from game.content.model import Content
from game.rules import concentration, resist, riders
from game.rules.catch import catch, catchable
from game.rules.events import Events
from game.rules.items import drop
from game.state.model import Figure, Game


def hurt(game: Game, content: Content, target: Figure, damage: int, told: Events, rng=None, dtype: str = ""):
    damage, said = resist.taken(game, content, target, damage, dtype)
    notes = [said] if said else []
    if damage == 0 and not said:
        notes.append(f"{target.name} takes no damage")
    target.hp = max(0, target.hp - damage)
    endured = riders.endure(game, content, target) if damage > 0 else None
    told(("hit", target.id))
    concentration.hurt(game, content, target, damage, rng, told)
    creature = catchable(content, target)
    if target.hp == 0 and creature:
        concentration.fall(game, content, target)
        catch(game, content, target.id, on_event=told)
    elif target.hp == 0:
        target.down = True
        concentration.fall(game, content, target)
        told(("down", target.id))
    elif creature and damage > 0:
        hand = next((h for h in ("right", "left") if h in target.holds), None)
        if hand:
            told(("drop", drop(game, target.id, hand).id))
    return damage, notes + ([endured] if endured else [])
