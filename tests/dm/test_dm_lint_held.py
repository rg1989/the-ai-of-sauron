"""The narration lint, part 3: who a thing belongs to, things drawn or put on, scenery (findings 1, 5, 10)."""

from game.state.model import GroundItem, Held
from tests.dm.fixtures import has, make_game, narrate

# The owner is a figure named before the thing, not just the nearest one (finding 1)


def test_a_hero_hitting_a_creature_with_his_own_staff_is_fine():
    assert narrate("Roman whacks Nib with his staff.") == []


def test_a_hero_poking_a_creature_with_her_own_dagger_is_fine():
    assert narrate("Nina pokes Nib with her dagger.") == []


def test_holding_after_a_comma_belongs_to_the_subject():
    assert narrate("Nina grins at Nib, holding her dagger high.") == []
    assert narrate("Nib squeaks at Nina, clutching his pies.") == []


def test_a_thing_none_of_the_named_figures_has_is_refused_for_the_subject():
    problems = narrate("Nib grins at Roman, wearing sunglasses.")
    assert has(problems, "Nib does not have sunglasses")


def test_a_named_owner_still_decides():
    assert has(narrate("Roman swings at Nib's sword."), "Nib does not have a sword")


# Verbs that bring a thing out or put it on (finding 5)


def test_putting_on_sunglasses_is_refused():
    assert has(narrate("Nib puts on a pair of sunglasses."), "Nib does not have sunglasses")


def test_drawing_or_pulling_out_or_producing_is_refused_without_the_thing():
    assert has(narrate("Nib draws a dagger."), "Nib does not have a dagger")
    assert has(narrate("Nib pulls out a tiny sword."), "Nib does not have a sword")
    assert has(narrate("Gorp produces a key."), "Gorp does not have a key")


def test_drawing_ones_own_thing_is_fine():
    assert narrate("Nina draws her dagger.") == []
    assert narrate("Nina pulls out her dagger.") == []


def test_grabbing_a_thing_nobody_has_is_refused():
    assert has(narrate("Gorp grabs a broom and swings."), "Gorp does not have a broom")


def test_grabbing_a_thing_someone_here_holds_is_left_to_the_give():
    assert narrate("Nina snatches a pie from the stack.") == []


def test_grabbing_a_ground_item_is_left_to_the_pick_up():
    game = make_game()
    game.ground.append(GroundItem(id="g4", item="quarterstaff", zone="thimblewick", cell=(10, 21)))
    game.figures["roman"].holds.clear()
    assert narrate("Roman grabs a staff off the cobbles.", game) == []


def test_wearing_in_a_crown_is_refused():
    assert has(narrate("Gorp, in a paper crown, bows."), "Gorp does not have a crown")


def test_hiding_in_a_barrel_is_not_wearing_it():
    assert not has(narrate("Gorp hides in a barrel."), "does not have")


def test_two_adjectives_may_stand_between_owner_and_thing():
    assert has(narrate("Nib's little red hat bobs."), "Nib does not have a hat")


def test_the_draw_line_of_yesterday_still_holds_nothing():
    assert narrate("Nib draws himself up to his full height.") == []


# Scenery and owners of resting things (finding 10)


def test_a_named_owners_thing_resting_is_not_lying_around():
    assert narrate("Roman's staff rests on his shoulder.") == []


def test_hugging_the_scenery_is_fine():
    assert narrate("Gorp hugs the crate.") == []


def test_plural_things_said_to_sit_here_must_lie_here():
    assert has(narrate("Two pies sit on the rim of the old well."), "No pie lies here")
    game = make_game()
    game.ground.append(GroundItem(id="g5", item="pie", zone="thimblewick", cell=(9, 22)))
    assert narrate("Two pies sit on the rim of the old well.", game) == []


def test_a_fork_held_by_the_fork_holder_is_fine():
    game = make_game()
    game.figures["gorp"].holds["left"] = Held("fork")
    assert narrate("Roman glares at Gorp, brandishing his staff, and Gorp waves his fork.", game) == []


def test_a_simile_does_not_hold_its_thing():
    # from the old game's log: the shield is what the pie is like
    assert narrate("Nib drops his stack, snatches up a pie like a shield, and hurls it at Roman.") == []
