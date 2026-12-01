"""The review of the down rule (2026-11-15, the change "the DM tells no blow before the dice"): the words it missed,
the words it refused that tell no fall, a heal told in the past, a name after the verb, and a pronoun. A fight is on
and Nina stands at 2 of 9 unless a test says otherwise (tests/dm/test_dm_lint_down.py has the first cases)."""

import pytest

from game.dm.lint import lint
from game.dm.reply import Say
from tests.dm.fixtures import CONTENT, fighting_game, has, narrate
from tests.dm.test_dm_lint_down import NOT_DOWN, RUN_135, nina_at_two

NOBODY = "Nobody here is down: tell a blow and what it did only from the dice the game rolled."


def standing():
    return nina_at_two(fighting_game())


def told_down(problems) -> bool:
    return has(problems, NOT_DOWN) or has(problems, NOBODY)


# A hero healed in this answer (hp_before 0) may be told as having been down a moment ago.
HEALED_PAST = [
    "Golden light wakes Nina, who was out cold a moment ago.",
    "Nina, knocked silly a moment ago, wakes up.",
    "Nina was knocked silly a moment ago, but she is up now.",
]


@pytest.mark.parametrize("text", HEALED_PAST)
def test_a_hero_healed_in_this_answer_may_be_told_as_having_been_down(text):
    game = standing()
    game.figures["nina"].hp = 3
    assert not told_down(lint(Say("narrator", text), game, CONTENT, hp_before={"nina": 0}))


def test_a_hero_healed_in_this_answer_is_still_never_told_down_now():
    game = standing()
    game.figures["nina"].hp = 3
    problems = lint(Say("narrator", "Nina is down, knocked silly."), game, CONTENT, hp_before={"nina": 0})
    assert has(problems, f"Nina {NOT_DOWN}")


def test_the_run_line_is_refused_with_hp_before_too():
    problems = lint(Say("narrator", RUN_135), standing(), CONTENT, hp_before={"nina": 2})
    assert has(problems, f"Nina {NOT_DOWN}")


# A figure that drops flat on purpose, or falls about laughing, is not down (a dodge tells a miss the dice rolled).
NOT_FALLS = [
    "Nina drops to the ground to dodge the swipe.",
    "Nina drops to the floor and rolls under Gorp's claws.",
    "Nina drops to the ground just in time, and the claws whistle over her head.",
    "Gorp falls to the ground laughing.",
    "Gorp collapses to the floor in a sulk.",
    "Gorp drops to the ground and grovels.",
    "Nina is knocked out of the way by the cart.",
    "The cart knocks Gorp out of the way.",
    # moving down, not falling
    "Nina goes down first.",
    "Nina goes down again into the dark.",
    "Nina goes down quickly, hand over hand.",
    "Nina goes down low and rolls past Gorp.",
    "Nina goes down after Gorp.",
    # words the wider rule must not catch
    "Nina laughs as the cart collapses.",
    "Nib's tower of pies collapses.",
    "Gorp wants out of the fight.",
    "Nina can't act fast enough to catch the pie.",
    "Gorp squeaks senseless nonsense.",
    "Gorp's out of pies.",
    "Nina is out of breath.",
    "Roman knocks down Nina's pie.",
    "Nib knocks down the pie.",
    "Gorp knocks her pie down.",
    "Gorp knocks his pie down.",
    "Gorp knocks the wind out of Nina.",
    "They go down the well.",
    "It goes down with a crash.",
    # recordings/after-slice/fight-framing-critic-1440 [157]: Gorp's real hit left Nina at 4 HP, standing
    "Gorp's claws rake true, and Nina crumples to her knees among the crumbs.",
    "Nina collapses to one knee.",
]


@pytest.mark.parametrize("text", NOT_FALLS)
def test_words_that_tell_no_fall_pass(text):
    assert not told_down(narrate(text, standing()))


# Ways of telling Nina down that the first rule let through.
MORE_DOWN = [
    "Nina goes down in a heap.",
    "Nina goes down at once.",
    "Nina goes down to the ground.",
    "Nina goes down under Gorp's claws.",
    "Nina goes down from the blow.",
    "Nina is down on the rails, eyes rolling.",
    "Nina is down by the cart.",
    "Nina is down there on the rails, not moving.",
    "Nina crumples.",
    "Nina collapses.",
    "Nina falls down.",
    "Nina keels over.",
    "Nina is knocked unconscious.",
    "Nina is unconscious.",
    "Nina is out of the fight.",
    "Nina's out!",
    "That puts Nina on the floor.",
    "Nina can't act this round.",
    "Nina loses her turn.",
    "Nina skips her next turn.",
    "Down goes Nina!",
    "Nina sinks to the floor.",
    "Nina tumbles to the ground.",
    "Nina falls onto the floor.",
    "Nina collapses onto the rails.",
    "Nina slumps, senseless.",
    "The blow lays Nina out on the rails.",
    "Gorp knocks out Nina.",
    "Gorp knocks poor Nina silly.",
    "Gorp's swipe knocks Nina clean out.",
    "Gorp knocks Nina right out.",
    "Roman and Nina both go down.",
    "Nina and Roman are both down.",
]


@pytest.mark.parametrize("text", MORE_DOWN)
def test_more_ways_of_telling_a_standing_nina_down_are_refused(text):
    assert has(narrate(text, standing()), f"Nina {NOT_DOWN}")


def test_the_knocked_figure_is_named_not_the_one_who_knocks():
    problems = narrate("Gorp knocks out Nina.", standing())
    assert not has(problems, f"Gorp {NOT_DOWN}")


def test_a_name_after_the_verb_really_down_passes():
    game = fighting_game()
    nina = game.figures["nina"]
    nina.hp, nina.down = 0, True
    assert not told_down(narrate("Gorp knocks out Nina.", game))


@pytest.mark.parametrize("text", ["Nina, Roman and Folio are down.", "Nina, Roman, and Folio are down."])
def test_every_name_of_a_list_told_down_is_refused(text):
    problems = narrate(text, standing())
    assert all(has(problems, f"{name} {NOT_DOWN}") for name in ("Nina", "Roman", "Folio"))


PRONOUN_DOWN = [
    "She is down, knocked silly.",
    "Gorp's claws knock her out cold.",
    "Gorp knocks the wind out of Nina, and she is down.",
    "She is down, knocked silly, and misses the turn.",
    "She's down!",
    "She misses her next turn.",
    "She falls to the ground.",
    "Nina reels. She is out cold.",
    "Gorp knocks him silly.",
]


@pytest.mark.parametrize("text", PRONOUN_DOWN)
def test_a_pronoun_told_down_when_nobody_here_is_down_is_refused(text):
    assert has(narrate(text, standing()), NOBODY)


def test_a_pronoun_told_down_when_someone_here_is_down_passes():
    game = standing()
    roman = game.figures["roman"]
    roman.hp, roman.down = 0, True
    assert not told_down(narrate("He is down, knocked silly.", game))


def test_a_pronoun_told_down_outside_a_fight_passes():
    from tests.dm.fixtures import make_game

    assert not told_down(narrate("She is down, knocked silly.", make_game()))


def test_a_creature_that_bursts_into_paper_is_left_to_the_capture_rule():
    assert not has(narrate("Gorp collapses into a flutter of paper.", standing()), NOT_DOWN)


def test_a_creature_at_zero_may_crumple():
    game = standing()
    game.figures["gorp"].hp, game.figures["gorp"].down = 0, True
    assert not told_down(narrate("Gorp crumples.", game))


def test_a_hero_spoken_to_before_a_name_told_down_is_not_refused():
    # a recorded line (play-3): only Nina is told down; Roman is spoken to
    problems = narrate("Roman, Nina is down and the second little thief is right at your boots.", standing())
    assert has(problems, f"Nina {NOT_DOWN}") and not has(problems, f"Roman {NOT_DOWN}")
