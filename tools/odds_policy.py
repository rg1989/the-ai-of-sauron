"""How a hero plays its turn in the counted fights (tools/odds.py), through the game's own rules: the attack is
game/rules/attack.py resolve (it closes in for a melee blow within the movement left, as the attack command
does), the walk is game/rules/fight.py step (as the walk command does). Nothing here rolls a die itself.

    plain(game, content, hero_id, rng)  the nearest standing thief, the first attack on the sheet that can reach
                                        it (walking up if it must); nothing reaches: walk toward it as far as the
                                        movement goes, then try again (a ranged attack may reach now)
    best(game, content, hero_id, rng)   a thief already hurt and a spell that always hits with a use left: that
                                        spell on the most hurt such thief; else its spell attack on the nearest
                                        thief; else as plain
Each returns the attack's result (the resolve dict), or None when the hero did not attack. The caller ends the
turn. A heal is never used (the counted heroes simply attack).
"""

from game.content.model import Content
from game.rules import fight
from game.rules.armed import attacks_of
from game.rules.attack import resolve
from game.rules.grid import distance
from game.rules.spells import uses_left
from game.rules.walk import toward
from game.state.model import Attack, Figure, Game


def plain(game: Game, content: Content, hero_id: str, rng):
    target = nearest_thief(game, hero_id)
    if target is None:
        return None
    blow = _first_that_reaches(game, content, hero_id, target.id, rng)
    if blow is not None:
        return blow
    _walk_toward(game, content, hero_id, target, rng)
    return _first_that_reaches(game, content, hero_id, target.id, rng)


def best(game: Game, content: Content, hero_id: str, rng):
    me = game.figures[hero_id]
    finish = _finishing_spell(me, content)
    if finish is not None:
        for thief in _hurt_thieves(game):
            blow = resolve(game, content, hero_id, thief.id, finish.id, rng)
            if isinstance(blow, dict):
                return blow
    target = nearest_thief(game, hero_id)
    spell = next((a for a in _blows(me, content) if a.kind == "spell" and a.roll == "attack"), None)
    if target is not None and spell is not None:
        blow = resolve(game, content, hero_id, target.id, spell.id, rng)
        if isinstance(blow, dict):
            return blow
    return plain(game, content, hero_id, rng)


POLICIES = {"plain": plain, "best": best}


def nearest_thief(game: Game, hero_id: str) -> Figure | None:
    """The nearest foe of the fight still standing (as the crow flies; the first in the order on a tie)."""
    me = game.figures[hero_id]
    foes = [game.figures[fid] for fid in fight.foes_left(game)]
    if not foes:
        return None
    return min(foes, key=lambda f: distance(me.cell, f.cell))


def _blows(me: Figure, content: Content) -> list[Attack]:
    """The hero's attacks to hand, in the order of its sheet, without heals."""
    return [a for a in attacks_of(me, content) if a.roll != "heal"]


def _first_that_reaches(game: Game, content: Content, hero_id: str, target_id: str, rng):
    me = game.figures[hero_id]
    for attack in _blows(me, content):
        blow = resolve(game, content, hero_id, target_id, attack.id, rng)
        if isinstance(blow, dict):
            return blow
    return None


def _walk_toward(game: Game, content: Content, hero_id: str, target: Figure, rng=None) -> None:
    me = game.figures[hero_id]
    found = toward(game, content.zones[me.zone], me, target.cell, game.fight.move_left)
    if found and len(found[0]) > 1:
        fight.step(game, content, hero_id, found[0][-1], rng=rng)  # the foes' free swings roll these dice too


def _finishing_spell(me: Figure, content: Content) -> Attack | None:
    for attack in _blows(me, content):
        if attack.roll == "auto" and (attack.spell or uses_left(me, attack)):
            return attack
    return None


def _hurt_thieves(game: Game) -> list[Figure]:
    """The standing foes below their full health, the most hurt first."""
    foes = [game.figures[fid] for fid in fight.foes_left(game)]
    return sorted((f for f in foes if f.hp < f.max_hp), key=lambda f: f.hp)
