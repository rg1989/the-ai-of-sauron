"""The one rule of who notices a hero (docs/sight-and-sneak.md section 1, game/rules/notice_rule.py): a cone in
front of a foe out to its sight, a hearing ring of 2 squares all round for a hero walking normally, only the near
half of the cone for a hero who sneaks, blindsight all round, and always a clear line."""

from game.rules.cone import in_cone
from game.rules.notice_rule import HEARING, near, notices
from tests.rules.boards import cell, figure, zone

FIELD = ["." * 16] * 7


def nib(at="L4", facing=270, **kw):
    """A kobold looking west down the field (toward A4) unless told otherwise."""
    return figure("nib", at, side="foe", facing=facing, **kw)


def sees(foe, at, rows=FIELD, sneaking=False):
    return notices(zone(rows), foe, cell(at), frozenset(), sneaking)


def test_the_cone_is_centred_on_the_facing():
    eye = (5, 5)
    assert in_cone(eye, 180, 180, (5, 8))  # straight ahead (south)
    assert in_cone(eye, 180, 180, (8, 5))  # east: exactly half the cone, still in
    assert not in_cone(eye, 180, 180, (5, 2))  # straight behind
    assert not in_cone(eye, 180, 180, (7, 4))  # a little behind the east side
    assert in_cone(eye, 0, 90, (6, 2))  # 18 degrees off north
    assert not in_cone(eye, 0, 90, (8, 4))  # 72 degrees off north: outside a 90 degree cone
    assert in_cone(eye, 315, 180, (2, 5))  # west, from a figure facing north-west


def test_its_own_square_is_never_in_front_and_a_full_circle_takes_every_other():
    assert not in_cone((5, 5), 180, 180, (5, 5))
    assert in_cone((5, 5), 180, 360, (5, 2))


def test_a_hero_walking_normally_is_noticed_in_the_cone_out_to_its_sight():
    assert sees(nib(), "H4")  # 4 squares in front
    assert not sees(nib(), "G4")  # 5: too far
    assert sees(nib(), "I2")  # in front and to the side, 3.6 squares


def test_from_behind_only_the_hearing_ring_of_two_squares():
    assert HEARING == 2
    assert not sees(nib(facing=90), "H4")  # 4 squares behind it
    assert not sees(nib(facing=90), "I4")
    assert sees(nib(facing=90), "J4")  # 2 squares behind: heard
    assert sees(nib(facing=90), "K3")  # beside it, behind its shoulder
    assert not sees(nib(facing=90), "J3")  # 2 across and 1 up: 2.2 squares, out of earshot


def test_a_sneaking_hero_is_noticed_only_in_the_near_half_of_the_cone():
    assert near(4) == 2 and near(5) == 3 and near(1) == 1
    assert sees(nib(), "J4", sneaking=True)  # 2 in front
    assert not sees(nib(), "I4", sneaking=True)  # 3 in front: past the near half
    assert not sees(nib(facing=90), "K4", sneaking=True)  # right behind it: no hearing
    assert sees(nib(facing=90), "M4", sneaking=True)  # right in front of a kobold facing east


def test_every_notice_needs_a_clear_line():
    rows = ["." * 16] * 3 + ["..........#....."] + ["." * 16] * 3
    assert not sees(nib(), "J4", rows=rows)  # in front and 2 away, but the wall is between
    assert not sees(nib(facing=90), "J4", rows=rows)  # heard? not through a wall


def test_blindsight_notices_all_round_but_never_past_its_sight():
    cube = nib(facing=90, blindsight=12)
    assert sees(cube, "H4") and sees(cube, "H4", sneaking=True)  # 4 behind it, sneaking too
    assert not sees(cube, "G4")  # 5 behind: past its sight of 4
    assert not sees(nib(facing=90, blindsight=1), "J4", sneaking=True)  # a short blindsight is its own reach


def test_a_narrow_cone_misses_the_sides():
    owl = nib(cone=90)
    assert sees(owl, "I4")
    assert not sees(owl, "K1")  # 3 up and 1 in front: 72 degrees off its facing
    assert sees(owl, "K3")  # beside it, heard
