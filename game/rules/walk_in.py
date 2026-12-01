"""Where a newcomer walks in from (SPEC section 6: "a spawned figure walks in from the nearest edge or door"): the
nearest door, way out or edge square of the zone, by path, to the square it will stand on. It never pops up there,
and never walks out of a roofed building's door (play-2: a kobold guide came out of the Professor's tower).

    walk_in(game, zone, spot) -> [cell, ...]   the path from the entrance to `spot`, both included; [] when the
                                               spot is an entrance itself or nothing reaches it (it grows in)
"""

from game.content.model import Zone
from game.rules.board import locked_cells
from game.rules.path import FAR, route, search
from game.state.model import Game

Cell = tuple[int, int]


def entrances(zone: Zone) -> set[Cell]:
    """The doors (but those of roofed buildings), the ways out and the edge squares of the zone."""
    roofed = frozenset().union(*(b.cells for b in zone.buildings if b.roofed))
    found = {cell for door in zone.doors for cell in door.cells if cell not in roofed} | set(zone.exits)
    for x in range(zone.width):
        found |= {(x, 0), (x, zone.height - 1)}
    for y in range(zone.height):
        found |= {(0, y), (zone.width - 1, y)}
    return found


def walk_in(game: Game, zone: Zone, spot: Cell) -> list[Cell]:
    cost, came = search(zone, spot, FAR, frozenset(), locked_cells(game, zone))
    reached = [cell for cell in entrances(zone) if cell in cost]
    if not reached:
        return []
    start = min(reached, key=lambda c: (cost[c], c[1], c[0]))
    if start == spot:
        return []
    return list(reversed(route(came, spot, start)))
