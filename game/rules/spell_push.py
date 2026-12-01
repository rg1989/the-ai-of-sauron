"""A spell's push (Thunderwave, docs/heroes.md section 8): each creature that failed its save is pushed straight
away from the caster, the farthest first so that one does not block another; any size. It stops at anything in its
way, as the Push mastery does (game/rules/masteries.py).

    push_back(game, content, me, figures, squares, told)    tells ("push", path, figure id) for each one moved
"""

from game.content.model import Content
from game.rules.board import end_test
from game.rules.grid import distance
from game.state.model import Figure, Game


def _sign(n: int) -> int:
    return (n > 0) - (n < 0)


def _path(game: Game, content: Content, me: Figure, target: Figure, squares: int) -> list | None:
    zone = content.zones[target.zone]
    dx, dy = _sign(target.cell[0] - me.cell[0]), _sign(target.cell[1] - me.cell[1])
    ok = end_test(game, zone, target.id)
    path = [target.cell]
    for _ in range(squares):
        nxt = (path[-1][0] + dx, path[-1][1] + dy)
        if not ok(nxt):
            break
        path.append(nxt)
    return path if len(path) > 1 else None


def push_back(game: Game, content: Content, me: Figure, figures: list[Figure], squares: int, told) -> None:
    farthest = sorted(figures, key=lambda f: -distance(me.cell, f.cell))
    for fig in farthest:
        if fig.status != "here" or fig.down:
            continue
        path = _path(game, content, me, fig, squares)
        if path is not None:
            fig.cell = path[-1]
            told(("push", path, fig.id))
