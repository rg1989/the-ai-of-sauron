"""Travel from a few squares off (docs/notes/wiring.md): a hero of the party within TRAVEL_REACH of the exit may
go through it; outside a fight the hero who asked walks up to it first.

    beside(game, cell) -> bool
    walk_up(content, stage, hero, cell) -> bool    the stage's hero walked up within reach (a fork adopted)
"""

from game.rules import notice
from game.rules.grid import distance
from game.table.refusal import Refused

TRAVEL_REACH = 2  # squares between a hero of the party and the exit


def beside(game, cell) -> bool:
    return any(distance(f.cell, cell) <= TRAVEL_REACH for f in game.here() if f.side == "hero")


def walk_up(content, stage, hero: str, cell) -> bool:
    """Outside a fight the hero who asked walks up to an exit of the zone first, to the nearest square within reach
    that a walk can end on (a well's model covers the squares round its exit, so a click there means "go down")."""
    zone = content.zones.get(stage.game.zone)
    if stage.game.fight is not None or zone is None or cell not in zone.exits:
        return False
    me = stage.game.figures[hero].cell
    reach = range(-TRAVEL_REACH, TRAVEL_REACH + 1)
    near = [(cell[0] + dx, cell[1] + dy) for dx in reach for dy in reach]
    for spot in sorted(near, key=lambda c: (distance(me, c), c)):
        trial = stage.fork()
        try:
            trial.walk(hero, spot)
        except Refused:
            continue
        if beside(trial.game, cell) or notice.noticed(trial.game, content):
            stage.adopt(trial)  # beside the way out, or stopped where a hostile saw the hero
            return True
    return False
