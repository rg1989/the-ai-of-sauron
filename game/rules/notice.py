"""Who notices the party: a group (the pie thieves; a foe without a group is its own) with a standing member that
notices a hero on the party's zone by the one rule (game/rules/notice_rule.py: its cone out to its own `sight`,
NOTICE squares when its entry gives none, its hearing ring, the near half for a sneaking hero, a clear line).
Ported from the old staging.aggro.
The caller records the group in game.noticed and decides what follows (a fight, a talk beat).
"""

from game.content.model import Content
from game.rules.board import in_zone, open_doors, standing
from game.rules.grid import distance
from game.rules.watch import key_of, sees
from game.state.model import Game

NOTICE = 4  # squares: the sight of a figure whose entry gives none


def noticed(game: Game, content: Content) -> list[str]:
    """The groups not yet in game.noticed that notice a hero now, the nearest first."""
    zone = content.zones[game.zone]
    here = [f for f in in_zone(game, game.zone) if standing(f)]
    heroes = [f for f in here if f.side == "hero"]
    doors = open_doors(game)
    nearest: dict[str, int] = {}
    for member in here:
        key = key_of(member)
        if member.side == "hero" or key is None or key in game.noticed:
            continue
        for hero in heroes:
            if sees(zone, member, hero.cell, doors, hero.sneaking):
                gap = distance(member.cell, hero.cell)
                nearest[key] = min(gap, nearest.get(key, gap))
    return sorted(nearest, key=lambda group: (nearest[group], group))
