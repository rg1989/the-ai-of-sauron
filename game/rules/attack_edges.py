"""Advantage and disadvantage of an attack roll (moved out of game/rules/attack.py), by the SRD 5.2.1.

    edges(game, content, me, target, attack) -> (advantage, disadvantage, notes)

Unseen: the opening blow from a square the target does not notice (game/rules/opening.py). Pack tactics: advantage
when another standing member of the attacker's side stands beside the target. A ranged
attack has disadvantage while a foe stands beside the attacker. Armour the hero is not trained in gives disadvantage
on its weapon attacks. Heavy: disadvantage with a Heavy melee weapon under Strength 13, a Heavy ranged one under
Dexterity 13. Then the features (game/rules/riders.py), the spells (game/rules/spell_effects.py) and the marks of
the basic moves (game/rules/marks.py: Dodge, Hidden, Help), and a hero's jinx (game/rules/jinx.py: a mishap).
"""

from game.content.model import Content
from game.rules import jinx, marks, opening, riders, spell_effects, weapons
from game.rules.armed import weapon_of
from game.rules.board import in_zone, opposed, same_team, standing
from game.rules.grid import adjacent
from game.rules.sheets import untrained_armour
from game.state.model import Attack, Figure, Game

RANGED = ("ranged", "spell")


def edges(game: Game, content: Content, me: Figure, target: Figure, attack: Attack) -> tuple[bool, bool, list]:
    others = [f for f in in_zone(game, me.zone) if f.id not in (me.id, target.id) and standing(f)]
    traits = [str(t).lower() for t in content.kinds.get(me.kind, {}).get("traits", [])]
    adv = "pack tactics" in traits and any(same_team(f, me) and adjacent(f.cell, target.cell) for f in others)
    dis = attack.kind in RANGED and any(opposed(f, me) and adjacent(f.cell, me.cell) for f in others + [target])
    dis = dis or (attack.kind != "spell" and untrained_armour(game, content, me))  # a Strength or Dexterity roll
    heavy = _heavy(game, content, me, attack)
    more_adv, more_dis, notes = riders.edges(game, me, target, attack)
    spelled_adv, spelled_dis, said = spell_effects.edges(game, content, me, target)
    marked_adv, marked_dis, marked = marks.edges(game, me, target)  # Dodge, Hidden, Help (game/rules/moves.py)
    unseen = opening.edge(game, me, target)  # the opening blow from an unnoticed square (docs/sight-and-sneak.md)
    first = ([opening.UNSEEN] if unseen else []) + (["Pack tactics: advantage"] if adv else [])
    notes = first + ([heavy] if heavy else []) + notes
    adv = adv or unseen or more_adv or spelled_adv or marked_adv
    jinxed = jinx.edge(game, me)  # bad luck after a mishap of the DM's patience
    dis = dis or bool(heavy) or more_dis or spelled_dis or marked_dis or bool(jinxed)
    return adv, dis, notes + said + marked + ([jinxed] if jinxed else [])


def _heavy(game: Game, content: Content, me: Figure, attack: Attack) -> str | None:
    item = weapon_of(attack, content)
    sheet = riders.sheet_of(game, content, me)
    if item is None or not sheet:
        return None
    return weapons.heavy_note(sheet, content, item)
