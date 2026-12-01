"""The narration lint, part 1: the speaker, names and who is here (SPEC section 6). The tests are the spec."""

from game.dm.lint import lint
from game.dm.reply import Say
from tests.dm.fixtures import CONTENT, has, make_game, narrate, spoken

# The speaker


def test_the_narrator_may_speak():
    assert narrate("A crash and a squeal from Well Lane.") == []


def test_a_figure_here_may_speak():
    assert spoken("nib", "Nobody saw anything!") == []


def test_scratch_may_not_speak():
    problems = spoken("scratch", "Psst, over here!")
    assert has(problems, "scratch")
    assert has(problems, "not on the BOARD")


def test_a_hero_never_speaks_through_the_dm():
    assert has(spoken("roman", "I shall have that pie."), "players speak for their heroes")


def test_a_figure_in_another_zone_may_not_speak():
    assert has(spoken("snikk", "One copper a step!"), "Snikk is not here")


def test_a_caught_figure_may_not_speak():
    game = make_game()
    game.figures["gorp"].status = "caught"
    assert has(spoken("gorp", "Sorry!", game), "Gorp is not here")


def test_a_speaker_named_by_name_is_told_the_id():
    assert has(spoken("Nib", "Mine!"), "use the id nib")


# Names


def test_an_invented_name_mid_sentence_is_refused():
    assert has(narrate("A kobold called Scratch waves from the bush."), "'Scratch' names someone who does not exist")


def test_an_invented_name_starting_a_line_with_a_kind_is_refused():
    assert has(narrate("Scratch the kobold grins at Roman."), "'Scratch'")


def test_an_invented_name_starting_a_line_and_speaking_is_refused():
    assert has(narrate("Scratch squeaks a greeting."), "'Scratch'")


def test_a_figure_may_name_an_invented_person_neither():
    assert has(spoken("nib", "Scratch told me to do it!"), "'Scratch'")


def test_people_and_heroes_here_are_fine():
    assert narrate("Nib squeaks at Roman and Nina, and Gorp hides behind Folio.") == []


def test_a_part_of_a_name_is_fine():
    assert narrate("Up in the tower, the Professor sneezes.") == []


def test_people_elsewhere_may_be_named_as_elsewhere_or_past():
    assert narrate("Maple's pies were the best in Thimblewick.") == []
    assert narrate("Far below, Snikk's toll bridge waits.") == []
    assert narrate("Long ago, Snikk ran a toll bridge.") == []


def test_act_words_and_places_are_fine():
    assert narrate("Bloomfest bunting flaps over Thimblewick.") == []
    assert narrate("The Grand Bestiary wants its pages back, says Folio.") == []
    assert narrate("Folio peers at the Missing Pages board, then at the Inkwell Tower.") == []
    assert narrate("In Well Lane, the kobolds freeze.") == []


def test_a_ready_hero_not_in_play_is_nobody():
    assert has(narrate("Then Dottie waves from the stall."), "'Dottie'")


def test_i_and_shouting_are_not_names():
    assert spoken("nib", "Oh dear, I think Gorp is crying.") == []
    assert spoken("nib", "Halt! NO PIES FOR YOU!") == []


def test_a_capital_starting_a_sentence_is_not_judged():
    assert narrate("Suddenly the wind picks up. Somewhere a bell rings.") == []


def test_a_players_own_words_are_never_linted():
    assert lint(Say("roman", "Scratch and Bob, come here!"), make_game(), CONTENT, spoken_by_player="roman") == []


# Who is here


def test_someone_elsewhere_said_to_arrive_is_not_here():
    assert has(narrate("Just then Maple arrives, flour flying."), "Maple Crumbsworth is not here")


def test_someone_in_another_zone_said_to_act_here_is_not_here():
    assert has(narrate("With a squeak, Snikk scurries out from behind the well."), "Snikk is not here")


def test_someone_elsewhere_said_to_be_coming_is_not_here():
    assert has(narrate("Nib gasps, for Maple is coming down the lane!"), "Maple Crumbsworth is not here")


def test_a_figure_may_claim_someone_is_coming():
    assert spoken("gorp", "Maple is coming!") == []


def test_someone_here_may_run():
    assert narrate("Nib runs for the old well.") == []


def test_a_new_creature_of_a_kind_needs_spawn():
    assert has(narrate("Another kobold leaps from the bush!"), "spawn it first")


def test_a_kind_with_nobody_of_it_here_is_not_here():
    game = make_game()
    game.figures["nib"].status = "caught"
    game.figures["gorp"].status = "caught"
    assert has(narrate("A kobold scurries past the stall.", game), "No kobold is here")


def test_a_kind_with_someone_of_it_here_is_fine():
    assert narrate("The kobolds scurry and squeak.") == []
