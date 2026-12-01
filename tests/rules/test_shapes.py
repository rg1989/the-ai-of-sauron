"""The squares of a cone and a cube (game/rules/shapes.py, docs/heroes.md section 8): a 15-ft cone is as wide as it
is long, 7 squares straight and 9 on a diagonal; a 15-ft cube is a 3 x 3 block beside the caster, snapped to one of
eight directions, and every square within 3 of the caster is inside the cube aimed at it."""

from game.rules.shapes import cells

EAST_CONE = {(1, 0), (2, -1), (2, 0), (2, 1), (3, -1), (3, 0), (3, 1)}
DIAGONAL_CONE = {(1, 1), (2, 1), (1, 2), (2, 2), (3, 1), (1, 3), (3, 2), (2, 3), (3, 3)}


def turned(found, fn) -> set:
    return {fn(x, y) for x, y in found}


def test_a_cone_aimed_east_is_seven_squares():
    assert set(cells("cone", 3, (0, 0), (3, 0))) == EAST_CONE
    assert set(cells("cone", 3, (10, 10), (11, 10))) == {(x + 10, y + 10) for x, y in EAST_CONE}


def test_a_cone_aimed_along_a_diagonal_is_nine_squares():
    assert set(cells("cone", 3, (0, 0), (2, 2))) == DIAGONAL_CONE


def test_a_cone_has_its_mirror_images():
    assert set(cells("cone", 3, (0, 0), (-3, 0))) == turned(EAST_CONE, lambda x, y: (-x, y))
    assert set(cells("cone", 3, (0, 0), (0, 3))) == turned(EAST_CONE, lambda x, y: (y, x))
    assert set(cells("cone", 3, (0, 0), (0, -2))) == turned(EAST_CONE, lambda x, y: (y, -x))
    assert set(cells("cone", 3, (0, 0), (-1, -1))) == turned(DIAGONAL_CONE, lambda x, y: (-x, -y))
    assert set(cells("cone", 3, (0, 0), (3, -3))) == turned(DIAGONAL_CONE, lambda x, y: (x, -y))


def test_a_shape_never_holds_the_caster_and_has_no_squares_aimed_at_itself():
    for kind in ("cone", "cube"):
        assert (0, 0) not in cells(kind, 3, (0, 0), (2, 1))
        assert cells(kind, 3, (0, 0), (0, 0)) == []


def test_a_cube_straight_ahead_is_three_columns_in_front_one_row_to_each_side():
    east = {(x, y) for x in (1, 2, 3) for y in (-1, 0, 1)}
    assert set(cells("cube", 3, (0, 0), (2, 0))) == east
    assert set(cells("cube", 3, (0, 0), (3, 1))) == east  # 2 * 3 >= 1, 2 * 1 < 3: straight east
    assert set(cells("cube", 3, (0, 0), (-1, 0))) == turned(east, lambda x, y: (-x, y))
    assert set(cells("cube", 3, (0, 0), (0, 2))) == turned(east, lambda x, y: (y, x))
    assert set(cells("cube", 3, (0, 0), (1, -3))) == turned(east, lambda x, y: (y, -x))


def test_a_cube_on_a_diagonal_touches_the_casters_corner():
    corner = {(x, y) for x in (1, 2, 3) for y in (1, 2, 3)}
    assert set(cells("cube", 3, (0, 0), (2, 1))) == corner  # 2 * 1 >= 2: a diagonal
    assert set(cells("cube", 3, (0, 0), (-3, 2))) == turned(corner, lambda x, y: (-x, y))
    assert set(cells("cube", 3, (0, 0), (-1, -1))) == turned(corner, lambda x, y: (-x, -y))
    assert set(cells("cube", 3, (0, 0), (2, -3))) == turned(corner, lambda x, y: (x, -y))


def test_a_cube_has_eight_placements_of_nine_squares():
    placements = set()
    for aim in [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]:
        found = cells("cube", 3, (0, 0), aim)
        assert len(found) == 9 and len(set(found)) == 9
        placements.add(frozenset(found))
    assert len(placements) == 8


def test_every_square_within_three_is_inside_the_cube_and_the_cone_aimed_at_it():
    near = [(x, y) for x in range(-3, 4) for y in range(-3, 4) if (x, y) != (0, 0)]
    for aim in near:
        assert (5 + aim[0], 5 + aim[1]) in cells("cube", 3, (5, 5), (5 + aim[0], 5 + aim[1]))
        assert (5 + aim[0], 5 + aim[1]) in cells("cone", 3, (5, 5), (5 + aim[0], 5 + aim[1]))
