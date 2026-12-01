"""In a fight the screen shows the turns: a line that tells who acts next or whose turn it is is refused
(wiring runs s2 [71] "Nina's turn, ..." and s3 [75] "Roman, ... What will you do?")."""

import pytest

from tests.dm.fixtures import fighting_game, has, narrate, spoken

TURN_CALLS = [
    "Nina's turn, with two pie-snatchers squaring up to her.",
    "Roman, the pie thieves are yours to handle.",
    "Your move, wizard.",
    "Roman — the pie thieves have Nina cornered. What will you do?",
    "It is now Gorp's go.",
    "Over to you, Nina.",
    "Nina acts next.",
    "Gorp clutches his pie and looks ready to bolt — what do Roman and Nina do?",
    "Roman, what now?",  # play-2 slice [80], [94]: said during Nina's turn
    "Nina, Gorp is yours — fight, befriend or trick?",  # play-2 slice [130]
    "Roman, your quarterstaff is ready: strike Gorp, or try something cleverer?",  # play-2 hand [73]
]


@pytest.mark.parametrize("text", TURN_CALLS)
def test_in_a_fight_a_narrator_line_that_calls_a_turn_is_refused(text):
    assert has(narrate(text, fighting_game()), "the screen shows whose turn it is")


def test_a_creature_calling_a_turn_is_refused_too():
    assert has(spoken("nib", "Your turn, tall one!", fighting_game()), "the screen shows whose turn it is")


@pytest.mark.parametrize(
    "text",
    [
        "Nib's pie wobbles as he ducks.",
        "Gorp takes a turn about the well, sniffing.",
        "The staff whistles past Gorp's ear.",
        "Nina, light as a leaf, slips past the barrel.",
        "Roman swings, and Gorp squeaks: what was that?",
    ],
)
def test_a_fight_line_that_calls_no_turn_passes(text):
    assert not has(narrate(text, fighting_game()), "the screen shows whose turn it is")


def test_outside_a_fight_a_choice_for_a_named_hero_is_fine():
    assert not has(narrate("Roman, what will you do?"), "the screen shows whose turn it is")


# play-3 slice [32], break [69], hand [51]: a hostile asked the heroes a question ("So, elf — fork or parley?"), then
# attacked or fled in the same beat, before anyone could answer.
FOE_QUESTIONS = [
    "So, elf — fork or parley?",
    "Down below, Snikk pays us in 'exposure'. What exactly is this deal of yours, tall one?",
    "Unless you have a better offer...?",
]


@pytest.mark.parametrize("text", FOE_QUESTIONS)
def test_in_a_fight_a_foe_asking_the_heroes_a_question_is_refused(text):
    assert has(spoken("nib", text, fighting_game()), "cannot wait for an answer")


def test_a_foe_may_shout_and_demand_in_a_fight():
    assert not has(spoken("nib", "Stand back! These pies are strategic assets!", fighting_game()), "cannot wait")


def test_outside_a_fight_a_foe_may_ask():
    from tests.dm.fixtures import make_game

    assert not has(spoken("nib", "So, elf — fork or parley?", make_game()), "cannot wait for an answer")


# rematch1 [89], in a fight: the narrator handed Roman the turn; YOURS caught only "Gorp is yours".
YOURS_BY_NAME = "Roman, the lane is yours: Nib and Gorp squeak side by side ahead of you."


def test_in_a_fight_a_hero_addressed_by_name_and_told_something_is_yours_is_refused():
    assert has(narrate(YOURS_BY_NAME, fighting_game()), "the screen shows whose turn it is")


@pytest.mark.parametrize(
    "text",
    [
        "Roman, the pies are all yours.",
        "The kobolds squeak. Nina, the barrels are yours to hide behind!",
        "Roman, the lane's yours.",  # review 2026-11-15: a contraction or an adverb before "yours"
        "Roman, it's all yours.",
        "Roman, the lane is now yours.",
        "Roman, they're yours.",
    ],
)
def test_other_hero_addressed_yours_calls_are_refused(text):
    assert has(narrate(text, fighting_game()), "the screen shows whose turn it is")


@pytest.mark.parametrize(
    "text",
    [
        "The lane is quiet.",
        "Gorp squeaks that the pie is yours, then clutches it tighter.",
        "Nib grins: the lane is yours, he says, if you pay.",
    ],
)
def test_a_yours_with_no_hero_addressed_at_the_start_passes(text):
    assert not has(narrate(text, fighting_game()), "the screen shows whose turn it is")


def test_outside_a_fight_a_hero_addressed_with_yours_passes():
    assert not has(narrate(YOURS_BY_NAME), "the screen shows whose turn it is")


def test_victory_or_this_is_yours_passes_while_figure_is_yours_is_refused():
    assert not has(narrate("Victory is yours!", fighting_game()), "the screen shows whose turn it is")
    assert not has(narrate("This is yours!", fighting_game()), "the screen shows whose turn it is")
    assert has(narrate("Gorp is yours!", fighting_game()), "the screen shows whose turn it is")


def test_brief_rhetorical_combat_taunts_pass_for_a_foe():
    assert not has(spoken("nib", "Is that all you've got?", fighting_game()), "cannot wait for an answer")
    assert not has(spoken("nib", "Hah! Had enough?", fighting_game()), "cannot wait for an answer")
