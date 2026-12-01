"""The narration lint, living things and the gone (play-1, acceptance item 1): an invented creature ("a very
indignant bee"), invented people ("heads peek from round doors", "the villagers only wave and cheer"), a creature
that fled told as here ("Gorp's ears perk up"), a caught one told as acting ("shall Nib lead you on"), a beard on a
hero who has none."""

from tests.dm.fixtures import has, make_game, narrate, spoken


def test_an_invented_creature_is_refused():
    problems = narrate("There is no kobold in that bush, though there is a very indignant bee.")
    assert has(problems, "No bee is on the BOARD")


def test_a_creature_in_a_simile_or_denied_is_fine():
    assert narrate("Nib buzzes about like a bee.") == []
    assert narrate("There is no bee here, nor anything else.") == []


def test_a_creature_a_figure_here_shows_is_fine():
    game = make_game()
    game.figures["folio"].looks = "a big book with a toad on its cover"
    assert narrate("The toad on Folio's cover blinks.", game) == []


def test_invented_villagers_who_act_are_refused():
    assert has(narrate("The villagers only wave and cheer."), "No villagers")


def test_heads_peeking_from_doors_are_refused():
    assert has(narrate("Bunting flutters as heads peek from round doors."), "No heads")


def test_a_figure_may_still_speak_of_villagers():
    assert spoken("nib", "The villagers will cheer for us!") == []


def test_a_creature_that_fled_is_not_here_by_its_ears_either():
    game = make_game()
    game.figures["gorp"].zone = "underburrow"
    assert has(narrate("Gorp's ears perk up, pie still hugged to his chest.", game), "Gorp is not here")


def test_a_caught_creature_does_not_lead_anyone():
    game = make_game()
    game.figures["nib"].status = "caught"
    assert has(narrate("Roman, Nina, shall Nib lead you on to the stash?", game), "Nib was caught")


def test_a_caught_creature_may_burst_into_pages():
    game = make_game()
    game.figures["nib"].status = "caught"
    assert narrate("Nib bursts into a flurry of pages.", game) == []


def test_a_beard_the_hero_does_not_have_is_refused():
    assert has(narrate("Roman strokes his beard thoughtfully."), "beard")


def test_food_metaphor_and_verb_creature_words_pass():
    assert narrate("Roast duck steams on the platter.") == []
    assert narrate("Goat cheese perfumes the air.") == []
    assert narrate("A spider web hangs in the corner.") == []
    assert narrate("She never bats an eye.") == []
    assert narrate("Roman ducks behind the barrel.") == []


def test_people_and_folk_pass_when_multiple_figures_stand_here():
    assert narrate("The people gather around the old well.") == []
    assert narrate("The folk watch quietly.") == []
    alone = make_game()
    for fid, fig in alone.figures.items():
        if fid != "roman":
            fig.zone = "underburrow"
    assert has(narrate("The people gather around the old well.", alone), "No people")


def test_caught_creature_contraction_acting_is_refused():
    game = make_game()
    game.figures["nib"].status = "caught"
    assert has(narrate("Nib's walking back to the well.", game), "Nib was caught")
