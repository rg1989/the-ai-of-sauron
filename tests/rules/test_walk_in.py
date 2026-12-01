"""Where a newcomer walks in from (game/rules/walk_in.py). Play-2 hand [161]: Peep the kobold guide walked out of
the Inkwell Tower's door, the Professor's house, while the line said she came round the bakery wall."""

from dataclasses import replace

from game.content.buildings import Building
from game.rules.walk_in import walk_in
from tests.rules.boards import cell, door, figure, game, zone

ROWS = [
    "...........",
    "...........",
    "...#####...",
    "...#...#...",
    "...##+##...",
    "...........",
    "...........",
    "...........",
    "...........",
    "...........",
    "...........",
]


def _zone(roofed: bool):
    z = zone(ROWS, doors=[door("the door", "F5")])
    shell = frozenset((x, y) for y in range(2, 5) for x in range(3, 8))
    return replace(z, buildings=(Building("house", "a house", shell, roofed),))


def test_a_newcomer_never_walks_out_of_a_roofed_building_s_door():
    z = _zone(roofed=True)
    path = walk_in(game([figure("roman", "F7")]), z, cell("F6"))
    assert path and path[0] != cell("F5")
    assert path[0][0] in (0, 10) or path[0][1] in (0, 10)  # an edge square


def test_the_door_of_a_yard_with_no_roof_is_a_way_in():
    z = _zone(roofed=False)
    path = walk_in(game([figure("roman", "F7")]), z, cell("F6"))
    assert path[0] == cell("F5")
