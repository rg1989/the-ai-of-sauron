from game.rules import fight, tactics
from tests.rules.boards import BOW, Dice, cell, content, figure, game, person, pies, way, zone

LANE = [
    "............",
    "............",
    "............",
    "....>.......",
]
BURROW = ["......", "......", "......"]
NIB_FLEES = {"when": "alone", "to": "E3", "exit": "E4", "then": {"zone": "underburrow", "cell": "B2"}}


def lane(*figures, flees=NIB_FLEES):
    lane_zone = zone(LANE, zone_id="lane", exits={"E4": way("underburrow", at="E4")}, under_sets=["E4"])
    burrow = zone(BURROW, zone_id="underburrow")
    people = [person("nib", "J2", zone_id="lane", flees=flees, group="pie-thieves")]
    g = game([f for f in figures], zone_id="lane", zones_open=["lane", "underburrow"])
    return g, content(lane_zone, burrow, people=people)


def kobold(fid, at, **kw):
    return figure(fid, at, side="foe", zone_id="lane", group="pie-thieves", **kw)


def hero(fid, at, **kw):
    return figure(fid, at, zone_id="lane", **kw)


def test_a_creature_beside_a_hero_attacks_it():
    g, c = lane(hero("roman", "C2"), kobold("gorp", "D2"), kobold("nib", "K1"))
    assert tactics.plan(g, c, "gorp") == [("attack", "roman", "claws")]


def test_it_prefers_the_hero_beside_an_ally():
    g, c = lane(hero("roman", "C2"), hero("nina", "E2"), kobold("gorp", "D2"), kobold("nib", "F2"))
    assert tactics.plan(g, c, "gorp") == [("attack", "nina", "claws")]


def test_else_it_walks_toward_the_nearest_hero_and_attacks_when_it_gets_there():
    g, c = lane(hero("roman", "A1"), kobold("gorp", "F1"), kobold("nib", "L4"))
    steps = tactics.plan(g, c, "gorp")
    kind, path = steps[0]
    assert kind == "walk" and path[0] == cell("F1") and path[-1] == cell("B1")
    assert steps[1] == ("attack", "roman", "claws")


def test_a_hero_too_far_is_only_walked_toward():
    g, c = lane(hero("roman", "A1"), kobold("gorp", "L1", speed=3), kobold("nib", "L4"))
    steps = tactics.plan(g, c, "gorp")
    assert len(steps) == 1
    kind, path = steps[0]
    assert kind == "walk" and path[-1] == cell("I1")


def test_a_posted_creature_never_walks_away_from_its_post():
    g, c = lane(hero("roman", "A1"), kobold("gorp", "F1", posted=True), kobold("nib", "L4"))
    assert tactics.plan(g, c, "gorp") == []


def test_a_ranged_creature_shoots_a_hero_in_range():
    g, c = lane(hero("roman", "A1"), kobold("gorp", "J1", attacks=[BOW]), kobold("nib", "L4"))
    assert tactics.plan(g, c, "gorp") == [("attack", "roman", "shortbow")]


def test_a_kobold_left_alone_flees_with_a_dash():
    g, c = lane(hero("roman", "A1"), kobold("nib", "J2"), kobold("gorp", "K4", status="caught"))
    steps = tactics.plan(g, c, "nib")
    kind, path, exit_cell = steps[0]
    assert kind == "flee" and exit_cell == cell("E4")
    assert path[0] == cell("J2") and path[-1] == cell("E3")


def test_it_does_not_flee_while_a_friend_stands():
    g, c = lane(hero("roman", "A1"), kobold("nib", "J2"), kobold("gorp", "K4"))
    assert tactics.plan(g, c, "nib")[0][0] == "walk"


def test_a_hurt_rule_fires_at_half_hp():
    hurt = {**NIB_FLEES, "when": "hurt"}
    g, c = lane(hero("roman", "A1"), kobold("nib", "J2", hp=5, max_hp=10), kobold("gorp", "K4"), flees=hurt)
    assert tactics.plan(g, c, "nib")[0][0] == "flee"
    g.figures["nib"].hp = 6
    assert tactics.plan(g, c, "nib")[0][0] == "walk"


def test_a_fleeing_kobold_reaches_the_well_and_appears_in_the_other_zone():
    nib = kobold("nib", "J2", holds=pies())
    g, c = lane(hero("roman", "A1"), nib, kobold("gorp", "K4", status="caught"))
    events = tactics.run(g, c, "nib", Dice())
    kind, who, path, exit_cell = events[0]
    assert (kind, who, exit_cell) == ("flee", "nib", cell("E4"))
    assert path[-1] == cell("E3")
    assert nib.zone == "underburrow" and nib.cell == cell("B2")
    assert nib.status == "here"
    assert len(nib.holds) == 2


def test_a_flee_too_long_for_one_dash_walks_part_of_the_way():
    nib = kobold("nib", "L1", speed=2)
    g, c = lane(hero("roman", "A4"), nib, kobold("gorp", "K4", status="caught"))
    events = tactics.run(g, c, "nib", Dice())
    assert events[0][0] == "walk"
    assert nib.zone == "lane"
    assert len(events[0][2]) - 1 == 4  # twice its speed


def test_a_flee_in_a_fight_spends_the_turn_and_leaves_the_fight():
    nib = kobold("nib", "J2")
    g, c = lane(hero("roman", "A1"), nib, kobold("gorp", "K4", status="caught"))
    fight.start(g, c, ["nib"], Dice(1, 20))  # nib first
    assert g.fight.current == "nib"
    tactics.run(g, c, "nib", Dice())
    assert g.fight.action_used is True and g.fight.move_left == 0
    assert fight.foes_left(g) == []
    assert fight.end_turn(g).id == "roman"


def test_run_walks_then_attacks_and_spends_the_movement():
    g, c = lane(hero("roman", "A1"), kobold("gorp", "F1"), kobold("nib", "L4"))
    fight.start(g, c, ["gorp", "nib"], Dice(1, 20, 2))
    assert g.fight.current == "gorp"
    events = tactics.run(g, c, "gorp", Dice(15, 3))
    assert events[0][0] == "walk"
    assert events[1][0] == "attack"
    assert events[1][1]["hit"] is True
    assert g.figures["roman"].hp == 5
    assert g.fight.move_left == 2
    assert g.figures["gorp"].cell == cell("B1")


def test_nothing_to_do_is_an_empty_turn():
    g, c = lane(hero("roman", "A1"), kobold("gorp", "F1", posted=True), kobold("nib", "L4"))
    assert tactics.run(g, c, "gorp", Dice()) == []
