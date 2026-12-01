"""A creature's choices in a fight (docs/decisions.md section 3): what it can do this turn, and a plan that takes
the decider's pick (`prefer`) while None keeps today's plan exactly."""

from game.rules import tactics
from tests.rules.boards import cell
from tests.rules.test_tactics import hero, kobold, lane


def test_the_heroes_in_reach_from_where_it_stands_are_its_choices():
    g, c = lane(hero("roman", "C2"), hero("nina", "E2"), kobold("gorp", "D2"), kobold("nib", "F2"))
    assert tactics.choices(g, c, "gorp") == tactics.Choices(heroes=("nina", "roman"), flee=False)


def test_a_hero_it_must_walk_to_is_no_choice_while_another_is_in_reach():
    g, c = lane(hero("roman", "C2"), hero("nina", "J2"), kobold("gorp", "D2"), kobold("nib", "L4"))
    assert tactics.choices(g, c, "gorp").heroes == ("roman",)


def test_with_nobody_in_reach_the_heroes_it_can_walk_to_and_strike_are_its_choices():
    g, c = lane(hero("roman", "A1"), hero("nina", "A4"), kobold("gorp", "D2"), kobold("nib", "L4"))
    assert tactics.choices(g, c, "gorp").heroes == ("nina", "roman")
    far = lane(hero("roman", "A1"), kobold("gorp", "L1", speed=3), kobold("nib", "L4"))
    assert tactics.choices(*far, "gorp").heroes == ()


def test_a_posted_creature_chooses_only_among_the_heroes_beside_it():
    g, c = lane(hero("roman", "A1"), kobold("gorp", "D1", posted=True), kobold("nib", "L4"))
    assert tactics.choices(g, c, "gorp").heroes == ()


def test_flee_is_a_choice_only_when_its_rule_fires():
    alone = lane(hero("roman", "A1"), kobold("nib", "J2"), kobold("gorp", "K4", status="caught"))
    assert tactics.choices(*alone, "nib").flee is True
    friend = lane(hero("roman", "A1"), kobold("nib", "J2"), kobold("gorp", "K4"))
    assert tactics.choices(*friend, "nib").flee is False


def test_none_keeps_todays_plan():
    for figures in (
        (hero("roman", "C2"), hero("nina", "E2"), kobold("gorp", "D2"), kobold("nib", "F2")),
        (hero("roman", "A1"), kobold("gorp", "F1"), kobold("nib", "L4")),
        (hero("roman", "A1"), kobold("nib", "J2"), kobold("gorp", "K4", status="caught")),
    ):
        g, c = lane(*figures)
        who = "gorp" if g.figures["gorp"].status == "here" else "nib"
        assert tactics.plan(g, c, who, prefer=None) == tactics.plan(g, c, who)


def test_a_preferred_hero_in_reach_is_the_target():
    g, c = lane(hero("roman", "C2"), hero("nina", "E2"), kobold("gorp", "D2"), kobold("nib", "F2"))
    assert tactics.plan(g, c, "gorp") == [("attack", "nina", "claws")]  # its own pick: beside a friend
    assert tactics.plan(g, c, "gorp", prefer="roman") == [("attack", "roman", "claws")]


def test_a_preferred_hero_it_can_walk_to_is_walked_to_and_struck():
    g, c = lane(hero("roman", "A1"), hero("nina", "A4"), kobold("gorp", "D2"), kobold("nib", "L4"))
    steps = tactics.plan(g, c, "gorp", prefer="nina")
    assert steps[0][0] == "walk" and steps[0][1][0] == cell("D2")
    assert steps[1] == ("attack", "nina", "claws")


def test_a_preferred_hero_it_cannot_strike_this_turn_leaves_its_own_plan():
    g, c = lane(hero("roman", "C2"), hero("nina", "J2"), kobold("gorp", "D2"), kobold("nib", "L4"))
    assert tactics.plan(g, c, "gorp", prefer="nina") == tactics.plan(g, c, "gorp")
    assert tactics.plan(g, c, "gorp", prefer="nobody") == tactics.plan(g, c, "gorp")


def test_fight_or_a_hero_passes_over_the_flee_and_flee_keeps_it():
    g, c = lane(hero("roman", "A1"), kobold("nib", "J2"), kobold("gorp", "K4", status="caught"))
    assert tactics.plan(g, c, "nib")[0][0] == "flee"
    assert tactics.plan(g, c, "nib", prefer="flee")[0][0] == "flee"
    fights = tactics.plan(g, c, "nib", prefer="fight")
    assert fights and fights[0][0] == "walk"
    assert tactics.plan(g, c, "nib", prefer="roman")[0][0] == "walk"
