"""What a figure watches (docs/sight-and-sneak.md section 4, game/rules/watch_area.py): the squares where a hero
walking normally would be noticed, where a sneaking one would be, and where the figure can walk in one turn, around
walls and figures, by the game's own paths; only squares the party knows, its own square left out."""

from game.rules.sight import hex_of
from game.rules.watch_area import area
from tests.rules.boards import cell, content, figure, game, zone

FIELD = ["." * 16] * 7
WALLED = ["." * 16] + ["..........#....."] * 5 + ["." * 16]  # a wall at K2..K6, in front of Nib


def board(rows=FIELD, known=None, **nib):
    nib = figure("nib", "L4", side="foe", facing=270, speed=3, **nib)
    g = game([figure("roman", "A1"), nib])
    z = zone(rows)
    squares = known if known is not None else [(x, y) for y in range(z.height) for x in range(z.width)]
    g.known = {"yard": hex_of(squares, z.width, z.height)}
    return g, content(z), nib


def cells(found: dict, key: str) -> set:
    return {tuple(c) for c in found[key]}


def test_the_head_of_the_answer_is_the_figures_own_numbers():
    g, c, nib = board()
    found = area(g, c, nib)
    assert {k: found[k] for k in ("id", "facing", "cone", "sight", "speed")} == {
        "id": "nib", "facing": 270, "cone": 180, "sight": 4, "speed": 3,
    }  # fmt: skip


def test_sees_is_the_cone_out_to_its_sight_and_the_hearing_ring_and_sneak_the_near_half():
    g, c, nib = board()
    found = area(g, c, nib)
    sees, sneak = cells(found, "sees"), cells(found, "sneak")
    assert cell("L4") not in sees  # its own square
    assert cell("H4") in sees and cell("G4") not in sees
    assert cell("M4") in sees and cell("M4") not in sneak  # behind it: heard, unless sneaking
    assert cell("J4") in sneak and cell("I4") not in sneak
    assert cell("O4") not in sees  # 3 behind
    assert sneak <= sees
    assert found["sees"] == sorted(found["sees"], key=lambda c: (c[1], c[0]))


def test_walks_goes_round_a_wall_and_never_onto_it():
    g, c, nib = board(WALLED)
    walks = cells(area(g, c, nib), "walks")
    assert cell("L4") not in walks and cell("K4") not in walks  # its own square, the wall
    assert cell("J4") not in walks  # 2 squares as the crow flies, 6 round the wall
    assert cell("L1") in walks and cell("O4") in walks  # 3 steps up, 3 back
    assert cell("J4") not in cells(area(g, c, nib), "sees")  # nor does it see through the wall


def test_only_squares_the_party_knows():
    known = [(x, y) for y in range(7) for x in range(9, 16)]  # J..P
    g, c, nib = board(known=known)
    found = area(g, c, nib)
    assert all(x >= 9 for x, _ in found["sees"] + found["sneak"] + found["walks"])
    assert cell("J4") in cells(found, "sees") and cell("I4") not in cells(found, "sees")


def test_a_hero_in_the_way_is_walked_round_and_not_onto():
    g, c, nib = board()
    g.figures["roman"].cell = cell("K4")
    walks = cells(area(g, c, nib), "walks")
    assert cell("K4") not in walks and cell("J4") in walks  # round Roman: 2 steps by a diagonal
