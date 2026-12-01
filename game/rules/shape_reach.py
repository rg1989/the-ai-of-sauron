"""Who a cone or a cube catches (docs/heroes.md section 8): the squares of the shape (game/rules/shapes.py) on the
map that the caster can see, and every creature standing on one of them.

    covered(game, content, me, entry, toward) -> [cell]    the squares the spell would cover aimed at `toward`
    caught(game, me, area) -> [figure]                       who stands there, the nearest to the caster first

A wall is total cover: a square the caster has no clear line to is not covered, and a square that blocks sight (a
wall, a closed door) holds no part of the spell. Friends are caught too; the caster never is.
"""

from game.content.model import Content
from game.rules.board import open_doors
from game.rules.grid import Cell, distance, line_of_sight
from game.rules.shapes import cells
from game.state.model import Figure, Game


def covered(game: Game, content: Content, me: Figure, entry: dict, toward: Cell) -> list[Cell]:
    shape = entry["shape"]
    zone = content.zones[me.zone]
    doors = open_doors(game, zone.id)
    out = []
    for cell in cells(shape["kind"], int(shape["size"]), me.cell, toward):
        if not zone.on_map(cell) or zone.blocks_sight(cell, doors):
            continue
        if line_of_sight(zone, me.cell, cell, doors):
            out.append(cell)
    return out


def caught(game: Game, me: Figure, area: list[Cell]) -> list[Figure]:
    squares = set(area)
    here = [f for f in game.figures.values() if f.zone == me.zone and f.status == "here" and f.id != me.id]
    found = [f for f in here if not f.down and f.cell in squares]
    return sorted(found, key=lambda f: (distance(me.cell, f.cell), f.id))
