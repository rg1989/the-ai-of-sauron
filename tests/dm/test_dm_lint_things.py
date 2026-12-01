"""The narration lint, part 2: things held, worn and lying around, near and far, and real lines that must pass."""

from game.state.model import GroundItem, Held
from tests.dm.fixtures import has, make_game, narrate, spoken, with_ground

FORK_LINE = "The one with a pie under each arm draws himself up to his full knee-height and brandishes a fork."


# Things in hands and on bodies


def test_yesterdays_fork_is_refused_and_the_pies_are_fine():
    problems = narrate(FORK_LINE)
    assert has(problems, "fork")
    assert not has(problems, "pie")


def test_the_fork_is_fine_when_nib_holds_one():
    game = make_game()
    game.figures["nib"].holds["left"] = Held("fork")
    assert narrate(FORK_LINE, game) == []


def test_gorp_balancing_pies_is_fine_when_he_holds_a_pie():
    assert narrate("Gorp, balancing a wobbling tower of pies, squeaks in alarm.") == []


def test_gorp_balancing_pies_is_refused_when_his_paws_are_empty():
    game = make_game()
    game.figures["gorp"].holds.clear()
    assert has(narrate("Gorp, balancing a wobbling tower of pies, squeaks.", game), "Gorp does not have pies")


def test_a_bush_wearing_sunglasses_is_refused():
    assert has(narrate("A bush wearing sunglasses rustles by the stall."), "sunglasses")


def test_a_bush_with_sunglasses_is_refused():
    assert has(narrate("A bush with sunglasses rustles by the stall."), "sunglasses")


def test_his_sunglasses_are_nibs():
    assert has(narrate("Nib pushes up his sunglasses."), "Nib does not have sunglasses")


def test_nibs_sunglasses_are_refused():
    assert has(narrate("Nib's sunglasses glint in the sun."), "Nib does not have sunglasses")


def test_what_the_model_shows_counts():
    assert narrate("Nib's clipboard rattles at his hip.") == []
    assert narrate("Folio, clutching a gold clasp, flaps.") == []


def test_what_heroes_hold_and_carry_counts():
    assert narrate("Roman swings his staff, and Nina twirls her dagger.") == []
    assert narrate("Roman, holding a lantern high, squints.") == []


def test_a_thing_nobody_holds_is_refused_for_its_holder():
    assert has(narrate("Folio clutches a sword in his pages."), "Folio does not have a sword")


def test_a_thing_let_go_is_not_refused():
    game = make_game()
    game.figures["nib"].holds.pop("left")
    game.figures["nib"].holds.pop("right")
    assert narrate("Nib drops his pie with a wail.", game) == []


def test_what_a_figure_says_about_things_is_not_checked():
    assert spoken("nib", "I shall set these pies upon you, with my fork!") == []


# Things lying around


def test_a_thing_said_to_lie_here_must_be_a_ground_item():
    assert has(narrate("A pie lies squashed on the cobbles."), "No pie lies here")
    assert narrate("A pie lies squashed on the cobbles.", with_ground(make_game())) == []


def test_a_key_in_the_grass_is_refused():
    assert has(narrate("A golden key lies in the grass."), "No key lies here")


def test_a_ground_item_of_another_kind_does_not_count():
    game = make_game()
    game.ground.append(GroundItem(id="g9", item="dagger", zone="thimblewick", cell=(3, 3)))
    assert has(narrate("A pie sits on the ground.", game), "No pie lies here")


def test_scenery_of_the_zone_may_stand_here():
    assert narrate("A crate sits by the stall.") == []


def test_a_thing_held_while_sitting_is_not_on_the_ground():
    assert narrate("Nib, holding a pie, sits on the rim of the old well.") == []


# Near and far


def test_figures_at_a_far_door_are_refused():
    problems = narrate("Nib and Gorp wait at the cottage door.")
    assert has(problems, "Nib is not near the cottage door")
    assert has(problems, "Gorp is not near the cottage door")


def test_a_figure_beside_a_far_hero_is_refused():
    game = make_game()
    game.figures["nib"].cell = (20, 25)
    assert has(narrate("Nib stands beside Roman.", game), "Nib is not near Roman")


def test_a_figure_beside_a_near_hero_is_fine():
    assert narrate("Nib stands beside Roman.") == []


def test_near_places_and_heroes_are_fine():
    assert narrate("Gorp lurks by the old well.") == []
    assert narrate("Folio flutters at Roman's side.") == []


# Lines from the old game that must not raise false alarms


def test_a_sound_tag_starts_a_new_sentence():
    assert narrate("Two kobolds freeze by the old well. <short pause> They squeak in alarm.") == []
    assert narrate("Nib gulps. <gasp> From the well comes a draught.") == []


def test_number_words_and_titles_are_not_names():
    assert spoken("folio", "'Chapter One,' I say, and Chapter Two follows.") == []
    assert spoken("nib", "Touch me and Boss Snikk will hear of it!") == []


def test_a_comma_ends_what_lies_around():
    assert narrate("The air is full of loose feathers, the lectern stands empty.") == []


def test_sitting_on_scenery_is_not_holding_it():
    assert narrate("Gorp wobbles on his crate, tail drumming.") == []


def test_has_puts_a_thing_on_a_figure():
    assert has(narrate("It sniffs. The bush has sunglasses."), "Nobody here has sunglasses")


def test_an_invented_name_starting_a_line_and_acting_is_refused():
    assert has(narrate("Scratch tugs Nina's sleeve."), "'Scratch'")
    assert has(narrate("Scratch scurries to the well."), "'Scratch'")


def test_a_common_word_starting_a_line_and_acting_is_fine():
    assert narrate("Everyone runs for the old well.") == []
    assert narrate("Laughter bursts from the stall.") == []


# Lines from the live probe (docs/notes/dm-core.md)


def test_a_thing_in_a_hyphenated_word_is_not_held():
    assert narrate("Roman's staff swings at the pie-thief!") == []
    assert narrate("Nib raises his pie-shaped clipboard.") == []


def test_a_swing_at_something_does_not_hold_it():
    assert narrate("Roman swings at the pie in Nib's claws.") == []


def test_a_title_case_chapter_heading_is_not_a_list_of_names():
    assert spoken("folio", "Chapter One: The Kobolds Stand In Plain Sight, By The Well.") == []


def test_a_hyphenated_invented_name_is_still_refused():
    assert has(narrate("Nib waves at Old-Scratch."), "'Scratch'")


def test_hyphenated_act_words_are_fine():
    assert spoken("nib", "The Toll-Bridge Company will hear of this!") == []


def test_a_figure_caught_in_this_reply_may_be_told_bursting():
    game = make_game()
    game.figures["gorp"].status = "caught"
    assert narrate("Gorp bursts into fluttering pages that zoom off toward the tower.", game) == []


def test_a_short_title_after_a_colon_is_a_heading():
    assert spoken("folio", "Chapter Three: The Chase. Do hurry, heroes!") == []


def test_a_title_starting_an_act_text_counts_as_act_words():
    assert spoken("nib", "Acquisitions, madam! Nib is Head of them.") == []


def test_a_verb_after_a_possessive_is_not_a_thing():
    assert narrate("Nina's shout rings across the Downs!") == []
    assert narrate("Nib's voice pipes up from the well.") == []


def test_an_adjective_may_stand_between_owner_and_thing():
    assert has(narrate("Nib's shiny sunglasses glint."), "Nib does not have sunglasses")
    assert has(narrate("Nib adjusts his battered hat."), "Nib does not have a hat")


def test_they_after_a_name_owns_the_thing_not_the_name():
    assert narrate("Nina, they are ten steps off and clutching pies tight.") == []
    assert has(narrate("Nina, they are clutching forks."), "Nobody here has")


def test_key_idioms_and_ring_to_it_are_not_refused_as_missing_things():
    assert narrate("Roman has a key detail to share.") == []
    assert narrate("With a key step forward, Nina pauses.") == []
    assert narrate("This key moment sits heavy in the lane.") == []
    assert narrate("His story has a hollow ring to it.") == []
    assert has(narrate("Roman holds a silver ring."), "Roman does not have a ring")
