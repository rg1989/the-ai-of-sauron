"""Who stands where on a zone: standing figures, sides, taken squares, doors, and the squares a walk may end on.

Shared by walk, attack, tactics, travel and notice. Pure reads of the Game and the Content; nothing here changes
the state.
"""

from game.content.model import Content, Door, Zone
from game.rules import doors
from game.rules.grid import distance
from game.state.model import Figure, Game

Cell = tuple[int, int]

ALLIES = {"hero": "party", "friend": "party", "foe": "foes"}  # neutral figures belong to neither


def standing(figure: Figure) -> bool:
    """On the board and able to act: here, not down, with hit points left."""
    return figure.status == "here" and not figure.down and figure.hp > 0


def opposed(a: Figure, b: Figure) -> bool:
    """The party (heroes and friends) and the foes are against each other; neutral figures are against nobody."""
    team_a, team_b = ALLIES.get(a.side), ALLIES.get(b.side)
    return team_a is not None and team_b is not None and team_a != team_b


def same_team(a: Figure, b: Figure) -> bool:
    team = ALLIES.get(a.side)
    return team is not None and team == ALLIES.get(b.side)


def in_zone(game: Game, zone_id: str) -> list[Figure]:
    """Every figure here (status "here") on that zone, down heroes too."""
    return [f for f in game.figures.values() if f.zone == zone_id and f.status == "here"]


def zone_of(content: Content, figure: Figure) -> Zone:
    return content.zones[figure.zone]


def taken(game: Game, zone_id: str, but: str | None = None) -> frozenset:
    """The squares someone stands on (down heroes too), except the figure `but`."""
    return frozenset(f.cell for f in in_zone(game, zone_id) if f.id != but)


def foe_squares(game: Game, me: Figure) -> frozenset:
    """The squares `me` cannot walk through: where standing figures opposed to it stand."""
    return frozenset(f.cell for f in in_zone(game, me.zone) if f.id != me.id and standing(f) and opposed(me, f))


def open_doors(game: Game, zone_id: str | None = None) -> frozenset:
    return doors.open_cells(game, zone_id)


def door_is_open(game: Game, door: Door, zone_id: str | None = None) -> bool:
    shown = open_doors(game, zone_id)
    return any(c in shown for c in door.cells)


def locked_cells(game: Game, zone: Zone, me: Figure | None = None) -> frozenset:
    """The squares of the locked doors that stand shut: nobody walks through them, but `me` through a door whose
    key it carries (game/rules/doors.py). An unlocked door stands open."""
    cells = set()
    for door in zone.doors:
        if (
            door.locked
            and not door_is_open(game, door, zone.id)
            and not doors.unlocked(game, zone.id, door)
            and not doors.opens_for(door, me)
        ):
            cells.update(door.cells)
    return frozenset(cells)


def doors_on(zone: Zone, steps: list[Cell]) -> list[Door]:
    """The doors a route goes through, in the order it meets them."""
    met = []
    for cell in steps:
        for door in zone.doors:
            if cell in door.cells and door not in met:
                met.append(door)
    return met


def open_on_the_way(game: Game, zone: Zone, steps: list[Cell]) -> None:
    """Every door a route goes through stands open afterwards (all its squares)."""
    for door in doors_on(zone, steps):
        doors.add_open(game, zone.id, door.cells)


def no_stop(zone: Zone) -> frozenset:
    """The squares no walk ends on: the ways out and the squares under a set piece."""
    return frozenset(zone.exits) | zone.under_sets | zone.blocked


def end_test(game: Game, zone: Zone, but: str | None = None):
    """A test of the squares a figure (`but`) may end a walk on: walkable, not a way out or under a set, and
    nobody else on it. Built once per walk, used for every square."""
    stops = no_stop(zone) | taken(game, zone.id, but)

    def ok(cell: Cell) -> bool:
        return zone.walkable(cell) and cell not in stops

    return ok


def near_first(cells, to: Cell) -> list[Cell]:
    """The cells nearest `to` first, then row by row."""
    return sorted(cells, key=lambda c: (distance(c, to), c[1], c[0]))
