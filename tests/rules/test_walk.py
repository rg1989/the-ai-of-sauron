from game.rules.walk import FREE_REACH, follow, walk
from tests.rules.boards import cell, content, door, figure, game, way, zone

CORRIDOR = [
    "#######",
    ".......",
    "#######",
]


def setup(rows, *figures, **zone_kw):
    z = zone(rows, **zone_kw)
    return game(list(figures)), content(z)


def test_a_walk_moves_the_figure_along_its_path():
    g, c = setup(CORRIDOR, figure("roman", "A2"))
    steps, cost = walk(g, c, "roman", cell("D2"))
    assert steps == [cell("A2"), cell("B2"), cell("C2"), cell("D2")]
    assert cost == 3
    assert g.figures["roman"].cell == cell("D2")
    assert g.figures["roman"].facing == 90


def test_a_friend_can_be_passed_but_not_stood_on():
    g, c = setup(CORRIDOR, figure("roman", "A2"), figure("nina", "B2"))
    steps, _ = walk(g, c, "roman", cell("D2"))
    assert cell("B2") in steps
    g, c = setup(CORRIDOR, figure("roman", "A2"), figure("nina", "E2"))
    steps, _ = walk(g, c, "roman", cell("E2"))
    assert steps[-1] == cell("D2")  # beside her, the nearer side


def test_a_foe_blocks_the_way():
    g, c = setup(CORRIDOR, figure("roman", "A2"), figure("nib", "C2", side="foe"))
    assert walk(g, c, "roman", cell("F2")) == "There is no way there."
    assert g.figures["roman"].cell == cell("A2")


def test_a_goal_on_a_figure_means_the_free_square_beside_it():
    g, c = setup(["......", "......"], figure("roman", "A1"), figure("nib", "F1", side="foe"))
    g.noticed.append("nib")  # Nib saw the party already: his sight stops nothing (tests/rules/test_watch.py)
    steps, _ = walk(g, c, "roman", "nib")
    assert steps[-1] == cell("E1")


def test_a_wall_goal_means_the_nearest_free_square_by_path():
    rows = [
        ".....",
        ".....",
        "..#..",
    ]
    g, c = setup(rows, figure("roman", "A1"))
    steps, _ = walk(g, c, "roman", cell("C3"))
    assert steps[-1] == cell("B2")


def test_a_walk_never_ends_on_an_exit_or_under_a_set():
    rows = [
        ".....",
        ".....",
        "..>..",
        "..>..",
    ]
    g, c = setup(rows, figure("roman", "A1"), exits={"C4": way("underburrow")}, under_sets=["C3", "C4"])
    steps, _ = walk(g, c, "roman", cell("C4"))
    end = steps[-1]
    assert end not in (cell("C3"), cell("C4"))
    assert end == cell("B3")  # the nearest square to the well the walk can end on, the shorter walk


def test_already_there():
    g, c = setup(CORRIDOR, figure("roman", "A2"))
    assert walk(g, c, "roman", cell("A2")) == "You are already there."


def test_off_the_map():
    g, c = setup(CORRIDOR, figure("roman", "A2"))
    assert walk(g, c, "roman", (40, 1)) == "That is off the map."


def test_out_of_reach_names_the_square():
    g, c = setup(CORRIDOR, figure("roman", "A2"))
    assert walk(g, c, "roman", cell("G2"), budget=3) == "G2 is out of reach."


def test_the_free_walk_budget_is_forty_squares():
    g, c = setup(["." * 45], figure("roman", "A1"))
    assert FREE_REACH == 40
    assert walk(g, c, "roman", (41, 0)) == "AP1 is out of reach."
    assert walk(g, c, "roman", (40, 0))[1] == 40


ROOM = [
    "#####",
    "#...#",
    "##+##",
    ".....",
]


def test_an_unlocked_door_on_the_way_opens():
    g, c = setup(ROOM, figure("roman", "C2"), doors=[door("the tower's door", "C3")])
    steps, _ = walk(g, c, "roman", cell("C4"))
    assert cell("C3") in steps
    assert cell("C3") in g.doors_open


def test_a_locked_door_refuses_by_its_name():
    g, c = setup(ROOM, figure("roman", "C2"), doors=[door("the bakery's door", "C3", lock=12)])
    assert walk(g, c, "roman", cell("C4")) == "The bakery's door is locked."
    assert g.figures["roman"].cell == cell("C2")
    assert g.doors_open == []


def test_a_locked_door_that_stands_open_lets_you_through():
    g, c = setup(ROOM, figure("roman", "C2"), doors=[door("the bakery's door", "C3", lock=12)])
    g.doors_open.append(cell("C3"))
    steps, _ = walk(g, c, "roman", cell("C4"))
    assert steps[-1] == cell("C4")


def test_a_door_of_two_squares_opens_whole():
    rows = ["#####", "#...#", "#++##", "....."]
    g, c = setup(rows, figure("roman", "C2"), doors=[door("the hall's door", "B3", "C3")])
    walk(g, c, "roman", cell("C4"))
    assert set(g.doors_open) == {cell("B3"), cell("C3")}


def test_a_follower_keeps_within_two_squares_of_the_hero_who_walked():
    folio = figure("folio", "A2", side="friend", follows="party")
    g, c = setup(CORRIDOR, figure("roman", "B2"), folio)
    walk(g, c, "roman", cell("G2"))
    moved = follow(g, c, "roman")
    assert [fid for fid, _ in moved] == ["folio"]
    assert g.figures["folio"].cell == cell("E2")


def test_a_follower_near_enough_stays():
    folio = figure("folio", "C2", side="friend", follows="party")
    g, c = setup(CORRIDOR, figure("roman", "A2"), folio)
    walk(g, c, "roman", cell("E2"))
    assert follow(g, c, "roman") == []
    assert g.figures["folio"].cell == cell("C2")


def test_only_followers_of_the_party_in_that_zone_follow():
    folio = figure("folio", "A2", side="friend", follows="party", zone_id="cellar")
    maple = figure("maple", "A2", side="neutral")
    g, c = setup(CORRIDOR, figure("roman", "B2"), folio, maple)
    walk(g, c, "roman", cell("G2"))
    assert follow(g, c, "roman") == []
    assert g.figures["maple"].cell == cell("A2")


def test_a_figure_beyond_the_budget_is_refused_by_name_not_walked_toward():
    field = ["............"] * 5
    g, c = setup(field, figure("roman", "A1"), figure("nib", "J4", side="foe"))
    assert walk(g, c, "roman", "nib", budget=6) == "Nib is out of reach."
    assert g.figures["roman"].cell == cell("A1")
    g.figures["nib"].cell = cell("K4")
    assert walk(g, c, "roman", "nib", budget=6) == "Nib is out of reach."


def test_a_figure_goal_ends_beside_it_even_when_a_farther_square_is_cheaper():
    field = ["............"] * 5
    g, c = setup(field, figure("roman", "A1"), figure("nib", "J4", side="foe"))
    g.noticed.append("nib")
    steps, cost = walk(g, c, "roman", "nib", budget=8)
    assert steps[-1] == cell("I3") and cost == 8


def test_arriving_on_a_square_inside_a_set_finds_the_free_squares_round_the_set():
    # fix-2: the old well's set blocks I25-K27, the Underburrow's ladder arrives at J26 in the middle of it, and
    # "There is no room for the party in Thimblewick" kept the party below
    from game.rules.walk import free_spots

    z = zone(["." * 7] * 7, blocked=["C3", "D3", "E3", "C4", "D4", "E4", "C5", "D5", "E5"])
    spots = free_spots(game([]), z, cell("D4"))
    assert len(spots) >= 3
    assert all(max(abs(s[0] - 3), abs(s[1] - 3)) == 2 for s in spots[:3])  # the ring round the set first
