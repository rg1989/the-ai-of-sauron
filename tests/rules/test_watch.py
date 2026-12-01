"""Enemies see you (docs/SPEC.md section 8a, game/rules/watch.py): a hero's walk stops on the first square inside a
hostile's sight, and the hostiles that saw act first."""

from dataclasses import replace

from game.rules import fight, walk, watch
from tests.rules.boards import Dice, cell, content, figure, game, zone

FIELD = ["." * 16] * 5


def lane(*figures, rows=FIELD, light=2):
    """A field where the party sees only `light` squares: these tests are about the hostiles' own sight."""
    return game(list(figures)), content(replace(zone(rows), light=light))


def kobold(fid, at, **kw):
    return figure(fid, at, side="foe", group=kw.pop("group", "pie-thieves"), **kw)


def test_a_walk_stops_on_the_first_square_a_hostile_sees():
    g, c = lane(figure("roman", "A3"), kobold("nib", "L3"))
    steps, _ = walk.walk(g, c, "roman", cell("P3"))
    assert steps[-1] == cell("H3")  # 4 squares from Nib: the edge of his sight
    assert g.figures["roman"].cell == cell("H3")


def test_the_sight_radius_is_the_hostiles_own():
    g, c = lane(figure("roman", "A3"), kobold("nib", "L3", sight=2))
    steps, _ = walk.walk(g, c, "roman", cell("P2"))
    assert steps[-1] in (cell("J3"), cell("J2"), cell("J4"))


def test_no_line_no_stop():
    rows = ["......#.........", "......#.........", "......#........."]
    g, c = lane(figure("roman", "A2"), kobold("nib", "J2"), rows=rows)
    steps, _ = walk.walk(g, c, "roman", cell("E2"))
    assert steps[-1] == cell("E2")


def test_a_group_that_noticed_the_party_stops_nobody_and_neither_do_friends():
    g, c = lane(figure("roman", "A3"), kobold("nib", "L3"), figure("maple", "L4", side="neutral", group="bakers"))
    g.noticed.append("pie-thieves")
    steps, _ = walk.walk(g, c, "roman", cell("P3"))
    assert steps[-1] == cell("P3")


def test_only_heroes_are_stopped_and_only_outside_a_fight():
    g, c = lane(figure("folio", "A3", side="friend"), kobold("nib", "L3"))
    steps, _ = walk.walk(g, c, "folio", cell("P3"))
    assert steps[-1] == cell("P3")


def test_a_hostile_who_sees_the_start_already_stops_nothing():
    g, c = lane(figure("roman", "J3"), kobold("nib", "L3"))
    steps, _ = walk.walk(g, c, "roman", cell("A3"))
    assert steps[-1] == cell("A3")


def test_who_sees_a_hero_now():
    g, c = lane(figure("roman", "H3"), kobold("nib", "L3"), kobold("gorp", "P3"))
    assert [f.id for f in watch.who_sees(g, c)] == ["nib"]


def test_the_hostiles_that_saw_act_first_in_their_own_order_then_everyone_by_initiative():
    g, c = lane(figure("roman", "H3", init=5), figure("nina", "G2"), kobold("nib", "L3"), kobold("gorp", "P3"))
    # d20 in order: roman 18, nina 15, nib 3, gorp 19
    started = fight.start(g, c, ["nib", "gorp"], Dice(18, 15, 3, 19), first=("nib",))
    assert started.order == ["nib", "roman", "gorp", "nina"]


def test_a_hero_whose_blow_opened_the_fight_acts_first_instead():
    g, c = lane(figure("roman", "H3"), kobold("nib", "L3"))
    started = fight.start(g, c, ["nib"], Dice(1, 20), opener="roman", first=("nib",))
    assert started.order == ["roman", "nib"]


def test_a_foe_without_a_group_keeps_its_own_watch():
    nib = kobold("nib", "L3", group=None)
    assert watch.key_of(nib) == "nib"
    assert watch.key_of(figure("maple", "A1", side="neutral")) is None


def test_a_walk_up_behind_a_hostile_stops_where_it_hears_the_hero():
    g, c = lane(figure("roman", "A3"), kobold("nib", "L3", facing=90))  # Nib looks east, away from Roman
    steps, _ = walk.walk(g, c, "roman", cell("K3"))
    assert steps[-1] == cell("J3")  # 2 squares behind it: heard (docs/sight-and-sneak.md section 1)


def test_a_sneaking_hero_walks_up_behind_a_hostile_unnoticed():
    g, c = lane(figure("roman", "A3", sneaking=True), kobold("nib", "L3", facing=90))
    steps, _ = walk.walk(g, c, "roman", cell("K3"))
    assert steps[-1] == cell("J3")  # he first spots Nib here and stops (spot_at), still unnoticed
    assert watch.who_sees(g, c) == []
    steps, _ = walk.walk(g, c, "roman", cell("K3"))  # Nib in sight now: the rest of the way in one walk
    assert steps[-1] == cell("K3")
    assert watch.who_sees(g, c) == []


def test_a_sneaking_hero_in_front_is_stopped_at_the_near_half_of_the_sight():
    g, c = lane(figure("roman", "A3", sneaking=True), kobold("nib", "L3", facing=270))
    steps, _ = walk.walk(g, c, "roman", cell("P3"))
    assert steps[-1] == cell("J3")  # 2 squares: half of Nib's 4


# Owner, 2026-11-22: "I might walk into a trap and only see it when I reach it". A hero's walk also stops on the
# first square from which the hero sees a hostile it did not see when it set out, before that hostile sees the hero.
def test_a_walk_stops_where_the_hero_first_sees_a_hostile():
    g, c = lane(figure("roman", "A3"), kobold("nib", "L3", sight=2), light=6)
    steps, _ = walk.walk(g, c, "roman", cell("P3"))
    assert steps[-1] == cell("F3")  # six squares from Nib: the edge of the hero's own sight


def test_a_hostile_seen_already_or_behind_a_wall_stops_nothing():
    g, c = lane(figure("roman", "H3"), kobold("nib", "L3", sight=1), light=6)
    steps, _ = walk.walk(g, c, "roman", cell("H5"))
    assert steps[-1] == cell("H5")  # Nib was in sight at the start
    rows = ["......#.........", "......#.........", "......#........."]
    g, c = lane(figure("roman", "A2"), kobold("nib", "J2", sight=1), rows=rows, light=6)
    steps, _ = walk.walk(g, c, "roman", cell("E2"))
    assert steps[-1] == cell("E2")
