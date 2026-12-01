"""A blow the player named that the reply did not do (fix-3: "I cast healing word on Roman." answered twice with a
lute chord and no heal, the action spent). On the hero's own fight turn, when the player's words name one of the
hero's own attacks (declares.py: a sentence that does not ask) and one figure standing here, and the reply's steps
used no action, the repair round is told the exact attack step to send. A heal on "myself" / "me" is the hero's
own (join review g2: "I cast healing word on myself." named no figure, and the turn was spent with no heal).

    missed_blow(game, hero_id, said, ctx) -> problem | None
"""

import json
import re

from game.dm.declares import declares_attack, spoken_names
from game.dm.scene_words import name_parts
from game.dm.words import WORD
from game.state.model import Game


def missed_blow(game: Game, hero_id: str | None, said: str | None, ctx) -> str | None:
    battle = game.fight
    hero = game.figures.get(hero_id) if hero_id else None
    if hero is None or said is None or battle is None or battle.current != hero.id:
        return None
    if ctx.used or ctx.result is not None or battle.action_used:
        return None
    attack = _named_attack(hero, said)
    if attack is None or not declares_attack(said, *spoken_names([attack])):
        return None
    target = _named_target(game, hero, said, attack)
    if target is None:
        return None
    step = {"do": {"act": "attack", "by": hero.id, "target": target.id, "attack": attack.id}}
    verb = "struck with" if attack.kind in ("melee", "ranged") else "cast"
    return (
        f"{hero.name}'s player {verb} {attack.name} at {target.name}, and the reply did not do it: send this step "
        f"first, then tell what happens: {json.dumps(step)}"
    )


def _named_attack(hero, said: str):
    """The hero's own attack named in the words (the longest name wins: "fire bolt" over "fire")."""
    found = [a for a in hero.attacks if re.search(rf"\b{re.escape(a.name)}\b", said, re.I)]
    return max(found, key=lambda a: len(a.name)) if found else None


SELF = {"myself", "me", "self"}


def _named_target(game: Game, hero, said: str, attack):
    """The one figure standing here (not the hero) that the words name; the hero for a heal on "myself"."""
    words = {w.lower().removesuffix("'s") for w in WORD.findall(said)}
    named = [f for f in game.here() if f.id != hero.id and set(name_parts(f.name)) & words]
    if len(named) == 1:
        return named[0]
    if not named and attack.roll == "heal" and words & SELF:
        return hero
    return None
