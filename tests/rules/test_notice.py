from game.rules.notice import NOTICE, noticed
from tests.rules.boards import content, figure, game, zone

LANE = ["..........", "..........", "....#....."]


def lane(*figures, rows=LANE):
    return game(list(figures)), content(zone(rows))


def kobold(fid, at, group="pie-thieves", **kw):
    return figure(fid, at, side="foe", group=group, **kw)


def test_a_group_notices_a_hero_within_four_squares_in_sight():
    assert NOTICE == 4
    g, c = lane(figure("roman", "A1"), kobold("nib", "E1"), kobold("gorp", "J1"))
    assert noticed(g, c) == ["pie-thieves"]


def test_five_squares_is_too_far():
    g, c = lane(figure("roman", "A1"), kobold("nib", "F1"))
    assert noticed(g, c) == []


def test_not_behind_a_wall():
    g, c = lane(figure("roman", "D3"), kobold("nib", "F3"))
    assert noticed(g, c) == []


def test_a_group_notices_once():
    g, c = lane(figure("roman", "A1"), kobold("nib", "E1"))
    g.noticed.append("pie-thieves")
    assert noticed(g, c) == []


def test_caught_members_and_ungrouped_neutrals_notice_nothing():
    g, c = lane(figure("roman", "A1"), kobold("nib", "C1", status="caught"), figure("bob", "B1", side="neutral"))
    assert noticed(g, c) == []


def test_a_foe_without_a_group_is_its_own_watch():
    g, c = lane(figure("roman", "A1"), kobold("bob", "B1", group=None))
    assert noticed(g, c) == ["bob"]


def test_each_figure_sees_as_far_as_its_own_sight():
    g, c = lane(figure("roman", "A1"), kobold("nib", "G1", sight=6))
    assert noticed(g, c) == ["pie-thieves"]
    g.figures["nib"].sight = 5
    assert noticed(g, c) == []


def test_sight_is_a_circle_not_a_square():
    g, c = lane(figure("roman", "A1"), kobold("nib", "D4", sight=4))  # 3 across, 3 down: 4.2 squares away
    assert noticed(g, c) == []


def test_the_nearest_group_comes_first():
    g, c = lane(figure("roman", "A1"), kobold("nib", "E1"), kobold("snikk", "B2", group="toll-company"))
    assert noticed(g, c) == ["toll-company", "pie-thieves"]


def test_heroes_on_other_zones_are_not_seen():
    g, c = lane(figure("roman", "A1", zone_id="cellar"), kobold("nib", "B1"))
    assert noticed(g, c) == []


def test_a_group_notices_only_what_its_cone_and_its_hearing_take_in():
    g, c = lane(figure("roman", "A1"), kobold("nib", "D1", facing=90))  # 3 squares behind Nib
    assert noticed(g, c) == []
    g.figures["roman"].cell = (1, 0)  # B1: 2 squares behind, heard
    assert noticed(g, c) == ["pie-thieves"]


def test_a_sneaking_hero_is_not_heard_from_behind():
    g, c = lane(figure("roman", "C1", sneaking=True), kobold("nib", "D1", facing=90))
    assert noticed(g, c) == []
    g.figures["roman"].sneaking = False
    assert noticed(g, c) == ["pie-thieves"]
