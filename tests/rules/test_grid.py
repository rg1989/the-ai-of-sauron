import pytest

from game.rules import grid
from tests.rules.boards import door, zone


def test_cell_names_follow_the_contract():
    assert grid.cell_name((0, 0)) == "A1"
    assert grid.cell_name((25, 0)) == "Z1"
    assert grid.cell_name((26, 0)) == "AA1"
    assert grid.cell_name((27, 0)) == "AB1"
    assert grid.cell_name((9, 25)) == "J26"
    assert grid.cell_name((2, 3)) == "C4"


def test_parse_cell_is_the_inverse():
    assert grid.parse_cell("J26") == (9, 25)
    assert grid.parse_cell(" c4 ") == (2, 3)
    assert grid.parse_cell("AB12") == (27, 11)
    for x, y in [(0, 0), (25, 3), (26, 41), (55, 41)]:
        assert grid.parse_cell(grid.cell_name((x, y))) == (x, y)


@pytest.mark.parametrize("bad", ["", "J", "26", "ABC1", "J2600", "J-1", "the well"])
def test_parse_cell_refuses_what_is_not_a_cell(bad):
    with pytest.raises(ValueError):
        grid.parse_cell(bad)


def test_distance_is_chebyshev():
    assert grid.distance((0, 0), (3, 1)) == 3
    assert grid.distance((2, 2), (2, 2)) == 0
    assert grid.distance((5, 1), (1, 5)) == 4


def test_adjacent_is_eight_ways_and_never_the_same_square():
    assert grid.adjacent((2, 2), (3, 3))
    assert grid.adjacent((2, 2), (2, 1))
    assert not grid.adjacent((2, 2), (2, 2))
    assert not grid.adjacent((2, 2), (4, 2))


def test_facing_points_along_a_step():
    assert grid.facing((2, 2), (2, 1)) == 0  # north
    assert grid.facing((2, 2), (3, 2)) == 90
    assert grid.facing((2, 2), (2, 3)) == 180
    assert grid.facing((2, 2), (1, 2)) == 270
    assert grid.facing((2, 2), (3, 3)) == 135


ROOM = [
    ".....",
    "..#..",
    ".....",
    "..+..",
    ".....",
]


def test_a_wall_between_blocks_sight():
    z = zone(ROOM)
    assert not grid.line_of_sight(z, (2, 0), (2, 2))
    assert grid.line_of_sight(z, (0, 0), (4, 0))


def test_the_end_squares_never_block():
    z = zone(ROOM)
    assert grid.line_of_sight(z, (2, 1), (2, 2))  # standing on the wall square, looking out
    assert grid.line_of_sight(z, (2, 0), (2, 1))  # looking at the wall itself


def test_a_closed_door_blocks_sight_and_an_open_one_does_not():
    z = zone(ROOM, doors=[door("the door", "C4")])
    assert not grid.line_of_sight(z, (2, 2), (2, 4))
    assert grid.line_of_sight(z, (2, 2), (2, 4), open_doors=frozenset({(2, 3)}))


def test_a_tall_set_hides_what_is_behind_it():
    z = zone(["....."], hides=["C1"])
    assert not grid.line_of_sight(z, (0, 0), (4, 0))


def test_bresenham_line_includes_both_ends():
    assert grid.line((0, 0), (3, 1)) == [(0, 0), (1, 0), (2, 1), (3, 1)]
    assert grid.line((1, 1), (1, 1)) == [(1, 1)]
