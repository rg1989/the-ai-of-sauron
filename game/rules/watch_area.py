"""What a figure watches (docs/sight-and-sneak.md section 4): the answer of GET /api/watch, by the same rule code as
every notice (game/rules/notice_rule.py) and the game's own paths (game/rules/path.py).

    area(game, content, fig) -> {"id", "facing", "cone", "sight", "speed", "sees", "sneak", "walks"}

- `sees`: the squares a hero could stand on where, walking normally, the figure would notice it (the cone out to
  its sight, the hearing ring, blindsight); `sneak`: where a sneaking hero would be noticed (the near half);
- `walks`: the squares it can end a walk on within `speed` squares of movement (a whole turn's, whatever it has
  spent in a fight), round walls, locked doors and the figures opposed to it, past its own side, as its own walk
  goes (an unlocked door opens on the way, a rough square costs 2);
- only squares the party knows (game/rules/sight.py known), never its own square; each list row by row, [x, y].
"""

from game.content.model import Content, Zone
from game.rules.board import end_test, foe_squares, locked_cells, open_doors
from game.rules.notice_rule import HEARING, notices
from game.rules.path import search
from game.rules.sight import known
from game.state.model import Figure, Game

Cell = tuple[int, int]


def area(game: Game, content: Content, fig: Figure) -> dict:
    zone = content.zones[fig.zone]
    knows = known(game, content)
    near = [c for c in _around(zone, fig) if c in knows and c != fig.cell and zone.walkable(c)]
    doors = open_doors(game)
    return {
        "id": fig.id,
        "facing": fig.facing,
        "cone": fig.cone,
        "sight": fig.sight,
        "speed": fig.speed,
        "sees": _listed(c for c in near if notices(zone, fig, c, doors)),
        "sneak": _listed(c for c in near if notices(zone, fig, c, doors, sneaking=True)),
        "walks": _listed(c for c in walks(game, zone, fig) if c in knows),
    }


def walks(game: Game, zone: Zone, fig: Figure) -> list[Cell]:
    """The squares the figure can end a walk on with one turn's movement, its own left out."""
    cost, _ = search(zone, fig.cell, fig.speed, foe_squares(game, fig), locked_cells(game, zone))
    ok = end_test(game, zone, fig.id)
    return [c for c, spent in cost.items() if c != fig.cell and spent <= fig.speed and ok(c)]


def _around(zone: Zone, fig: Figure) -> list[Cell]:
    """The squares of the map within the farthest the figure may notice (its sight, its hearing)."""
    reach = max(fig.sight, HEARING)
    x0, y0 = fig.cell
    rows = range(max(0, y0 - reach), min(zone.height, y0 + reach + 1))
    return [(x, y) for y in rows for x in range(max(0, x0 - reach), min(zone.width, x0 + reach + 1))]


def _listed(found) -> list[list[int]]:
    return [list(c) for c in sorted(found, key=lambda c: (c[1], c[0]))]
