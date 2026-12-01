"""Opportunity attacks by foes (SRD 5.2.1), so that Disengage means something: a standing foe of the fight that a
hero walks out of reach of (from within its melee reach to beyond it, along the walk's path) makes one melee attack
against the hero at that moment, by code; once a round (its reaction comes back at the start of its own turn:
game/rules/marks.py). Not after Disengage, and not at a hidden hero (the foe cannot see it leave). A hero who drops
to 0 stops on that square, and its turn is spent. Heroes make no opportunity attacks yet. A push is no walk.

    provoked(game, content, me, path) -> [(index, foe)]   who would strike, and on which square of the path (the
                                                          last square within its reach), in the order they come
    walk(game, content, me, path, rng, on_event) -> path  the figure, already moved to the path's end, walks it with
                                                          the strikes: the path it really walked (cut where it dropped)

Each strike tells ("reach", index, path) with the hero on that square, then the attack's own events
(game/rules/attack.py resolve), then ("opportunity", the resolve result).
"""

from game.content.model import Content
from game.rules.board import open_doors, opposed, standing
from game.rules.grid import distance, line_of_sight
from game.rules.walk import move_along
from game.state.model import Attack, Figure, Game

Cell = tuple[int, int]


def _blow(foe: Figure) -> Attack | None:
    return next((a for a in foe.attacks if a.kind == "melee"), None)


def _strikers(game: Game, me: Figure) -> list[Figure]:
    fight = game.fight
    if fight is None or me.side != "hero" or me.id in fight.disengaged or me.id in fight.hidden:
        return []
    figs = (game.figures.get(fid) for fid in fight.order)
    return [
        f
        for f in figs
        if f is not None
        and f.zone == me.zone
        and standing(f)
        and opposed(f, me)
        and f.id not in fight.reacted
        and _blow(f) is not None
    ]


def provoked(game: Game, content: Content, me: Figure, path: list[Cell]) -> list[tuple[int, Figure]]:
    zone = content.zones[me.zone]
    doors = open_doors(game, zone.id)
    found = []
    for foe in _strikers(game, me):
        reach = _blow(foe).reach
        for i in range(len(path) - 1):
            if distance(path[i], foe.cell) <= reach < distance(path[i + 1], foe.cell):
                if line_of_sight(zone, path[i], foe.cell, doors):
                    found.append((i, foe))
                    break
    order = game.fight.order if game.fight else []
    return sorted(found, key=lambda pair: (pair[0], order.index(pair[1].id)))


def walk(game: Game, content: Content, me: Figure, path: list[Cell], rng=None, on_event=None) -> list[Cell]:
    zone = content.zones[me.zone]
    at = 0
    for index, foe in provoked(game, content, me, path):
        if index > at:
            move_along(game, zone, me, path[at : index + 1])
            at = index
        elif at == 0 and path:
            me.cell = path[0]
        if on_event is not None:
            on_event(("reach", index, path))
        result = _strike(game, content, foe, me, rng, on_event)
        if on_event is not None and isinstance(result, dict):
            on_event(("opportunity", result))
        if not standing(me):
            _stopped(game)
            return path[: index + 1]
    if len(path) - 1 > at:
        move_along(game, zone, me, path[at:])
    elif path:
        me.cell = path[-1]
    return path


def _strike(game: Game, content: Content, foe: Figure, me: Figure, rng, on_event):
    from game.rules.attack import resolve  # the attack builds on walking (closing in)

    fight = game.fight
    fight.reacting = foe.id
    try:
        return resolve(game, content, foe.id, me.id, _blow(foe).id, rng, on_event)
    finally:
        fight.reacting = ""
        if foe.id not in fight.reacted:
            fight.reacted.append(foe.id)


def _stopped(game: Game) -> None:
    """The walker dropped: nothing is left of its turn."""
    fight = game.fight
    fight.move_left = 0
    fight.action_used = True
    fight.bonus_used = True
