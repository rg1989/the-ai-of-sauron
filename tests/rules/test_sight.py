"""Sight and the fog of war on tiny maps (docs/SPEC.md section 8a, game/rules/sight.py)."""

from dataclasses import replace

from game.rules import sight
from tests.rules.boards import cell, content, door, figure, game, zone

ROOM = [
    ".........",
    ".#######.",
    ".#.....#.",
    ".#.....+.",
    ".#.....#.",
    ".#######.",
    ".........",
]


def lit(rows, *figures, light=20, **kw):
    z = replace(zone(rows, **kw), light=light)
    return game(list(figures)), content(z)


def names(cells) -> set[str]:
    from game.rules.grid import cell_name

    return {cell_name(c) for c in cells}


def test_a_hero_sees_round_it_within_the_light():
    g, c = lit(["." * 9] * 9, figure("roman", "E5"), light=2)
    seen = sight.seen(g, c)
    assert cell("E3") in seen and cell("G5") in seen and cell("F6") in seen
    assert cell("E2") not in seen and cell("G7") not in seen  # 2 across and 2 down is 2.8 squares: outside


def test_walls_block_and_a_wall_in_view_is_seen():
    g, c = lit(ROOM, figure("roman", "D4"), doors=[door("the door", "H4")])
    seen = sight.seen(g, c)
    assert cell("F3") in seen and cell("B2") in seen and cell("H4") in seen  # the room, its walls, its shut door
    assert cell("A1") not in seen and cell("I4") not in seen  # outside the room


def test_an_open_door_lets_sight_through():
    g, c = lit(ROOM, figure("roman", "D4"), doors=[door("the door", "H4")])
    g.doors_open.append(cell("H4"))
    assert cell("I4") in sight.seen(g, c)


def test_sight_never_slips_through_a_corner_where_two_walls_touch():
    rows = [
        "..#..",
        ".#...",
        ".....",
    ]
    g, c = lit(rows, figure("roman", "C2"))
    assert cell("B1") not in sight.seen(g, c)  # the walls C1 and B2 touch at the corner between C2 and B1
    assert cell("D1") in sight.seen(g, c)


def test_windows_trees_and_tall_sets_block():
    g, c = lit(["..w..", "..T..", "....."], figure("roman", "A1"), hides=["C3"])
    seen = sight.seen(g, c)
    assert cell("E1") not in seen and cell("E2") not in seen
    g, c = lit(["....."], figure("roman", "A1"), hides=["C1"])
    assert cell("E1") not in sight.seen(g, c) and cell("C1") in sight.seen(g, c)


def test_followers_see_too_and_a_hero_who_is_down_does_not():
    g, c = lit(ROOM, figure("roman", "D4"), figure("folio", "I7", side="friend", follows="party"))
    assert cell("A7") in sight.seen(g, c)
    g.figures["folio"].follows = None
    assert cell("A7") not in sight.seen(g, c)
    g.figures["roman"].down = True
    assert sight.seen(g, c) == frozenset()


def test_only_figures_on_seen_squares_are_in_sight_but_the_party_always():
    g, c = lit(
        ROOM,
        figure("roman", "D4"),
        figure("nina", "A1", down=True),
        figure("nib", "I4", side="foe"),
        figure("prof", "E3", side="neutral"),
    )
    assert sight.in_sight(g, c) == {"roman", "nina", "prof"}


def test_what_was_seen_stays_known():
    g, c = lit(ROOM, figure("roman", "D4"), doors=[door("the door", "H4")])
    sight.remember(g, c)
    g.figures["roman"].cell = cell("I1")
    known = sight.known(g, c)
    assert cell("D4") in known and cell("I1") in known
    assert cell("D4") not in sight.seen(g, c)


def test_the_fog_is_hex_one_bit_a_square_row_by_row_the_first_in_the_highest_bit():
    W, H = 9, 2
    text = sight.hex_of({(0, 0), (8, 1)}, W, H)
    assert len(text) == 6 and text.startswith("80")
    assert sight.cells_of(text, W, H) == frozenset({(0, 0), (8, 1)})
    assert sight.cells_of("", W, H) == frozenset() and sight.cells_of("zz", W, H) == frozenset()
    g, c = lit(["." * 9] * 2, figure("roman", "A1"), light=0)
    assert sight.fog(g, c) == {"seen": "800000", "known": "800000"}


def test_the_known_squares_are_kept_per_zone():
    g, c = lit(ROOM, figure("roman", "D4"))
    sight.remember(g, c)
    assert set(g.known) == {"yard"} and cell("D4") in sight.cells_of(g.known["yard"], 9, 7)


def _roofed(rows, *figures, roofed=True):
    from game.content.buildings import Building

    inside = frozenset((x, y) for y in range(1, 6) for x in range(1, 8))
    z = replace(zone(rows, doors=[door("the door", "H4")]), light=20)
    z = replace(z, buildings=(Building("tower", "Inkwell Tower", inside, roofed),))
    return game(list(figures)), content(z)


def test_someone_inside_a_roofed_building_no_hero_stands_in_is_out_of_sight_even_through_its_open_door():
    # play-2 finding 8 and 22: the Professor in the shut tower showed as a ghost on its roof and spoke to the lane
    g, c = _roofed(ROOM, figure("roman", "I4"), figure("prof", "F4", side="neutral"))
    g.doors_open.append(cell("H4"))
    assert cell("F4") in sight.seen(g, c)  # the square is seen through the open door
    assert "prof" not in sight.in_sight(g, c)


def test_a_hero_inside_lets_the_party_see_who_is_in_there():
    g, c = _roofed(ROOM, figure("roman", "D4"), figure("prof", "F4", side="neutral"))
    assert "prof" in sight.in_sight(g, c)


def test_a_tall_thing_seen_from_one_side_is_seen_whole():
    # the well fills four squares: from the north only its near two are in a clear line, yet its roof and far
    # wall must not stand dark under the fog (join stage: the black well frame)
    g, c = lit(["." * 6] * 6, figure("roman", "C1"), hides=["C3", "D3", "C4", "D4"])
    seen = sight.seen(g, c)
    assert {cell("C3"), cell("D3"), cell("C4"), cell("D4")} <= seen
    assert cell("C5") not in seen and cell("C6") not in seen  # what is behind it stays hidden


def test_a_tall_thing_out_of_sight_stays_dark():
    g, c = lit(["." * 9], figure("roman", "A1"), hides=["H1", "I1"], light=3)
    assert cell("H1") not in sight.seen(g, c) and cell("I1") not in sight.seen(g, c)


def test_a_building_with_no_roof_hides_nobody():
    g, c = _roofed(ROOM, figure("roman", "I4"), figure("prof", "F4", side="neutral"), roofed=False)
    g.doors_open.append(cell("H4"))
    assert "prof" in sight.in_sight(g, c)
