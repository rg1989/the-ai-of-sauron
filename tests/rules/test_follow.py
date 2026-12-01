"""Followers trail the hero (game/rules/walk.py follow): along the path the hero walked, in file, on a loose leash."""

from game.rules.walk import follow, walk
from tests.rules.boards import cell, content, figure, game, zone

LANE = [
    "##########",
    "..........",
    "##########",
]
FIELD = ["........"] * 8


def setup(rows, *figures):
    return game(list(figures)), content(zone(rows))


def follower(fid: str, at: str):
    return figure(fid, at, side="friend", follows="party")


def cells(*names: str) -> list:
    return [cell(name) for name in names]


def test_a_follower_walks_the_heros_trail_and_stops_right_behind():
    """Round the corner the hero turned, not straight across the field to where the hero stopped."""
    g, c = setup(FIELD, figure("roman", "F2"), follower("folio", "B8"))
    trail = cells("B6", "B5", "B4", "B3", "B2", "C2", "D2", "E2", "F2")
    assert follow(g, c, "roman", trail) == [("folio", cells("B8", "B7", *"B6 B5 B4 B3 B2 C2 D2 E2".split()))]
    assert g.figures["folio"].cell == cell("E2")


def test_a_follower_beside_the_trail_joins_it_without_a_step_back():
    g, c = setup(FIELD, figure("roman", "B2"), follower("folio", "C7"))
    trail = cells("B7", "B6", "B5", "B4", "B3", "B2")
    assert follow(g, c, "roman", trail) == [("folio", cells("C7", "B6", "B5", "B4", "B3"))]


def test_a_follower_stays_until_the_hero_is_more_than_three_squares_away():
    g, c = setup(LANE, figure("roman", "B2"), follower("folio", "A2"))
    steps, _ = walk(g, c, "roman", cell("D2"))
    assert follow(g, c, "roman", steps) == []
    steps, _ = walk(g, c, "roman", cell("E2"))
    assert [who for who, _ in follow(g, c, "roman", steps)] == ["folio"]
    assert g.figures["folio"].cell == cell("D2")


def test_two_followers_end_in_file_behind_the_hero():
    g, c = setup(LANE, figure("roman", "C2"), follower("folio", "B2"), follower("maple", "A2"))
    steps, _ = walk(g, c, "roman", cell("J2"))
    follow(g, c, "roman", steps)
    assert g.figures["folio"].cell == cell("I2")
    assert g.figures["maple"].cell == cell("H2")


def test_a_trail_with_no_free_square_behind_the_hero_falls_back_to_the_nearest_square():
    g, c = setup(LANE, figure("roman", "J2"), figure("nina", "I2"), follower("folio", "A2"))
    follow(g, c, "roman", cells("I2", "J2"))
    assert g.figures["folio"].cell == cell("H2")
