"""In a fight a figure standing on the board is never told as down (the lead's run, recordings/mine/after1/beats.jsonl
[132]-[139]): before any die was rolled the narrator said "Nina is down, knocked silly, and misses the turn", and then
the dice said Gorp missed. Nina stood at 2 of 9 all the time. Outside a fight (the aftermath of a lost fight says the
heroes were knocked silly) and of a figure really down the words pass."""

import pytest

from tests.dm.fixtures import fighting_game, has, make_game, narrate

NOT_DOWN = "is not down"
RUN_132 = "Gorp spots Nina, squeaks, and lunges with both little claws!"
RUN_134 = "His claws catch Nina across the knee — she sits down hard on the mine rails, seeing little paper stars!"
RUN_135 = "Nina is down, knocked silly, and misses the turn."


def nina_at_two(game):
    nina = game.figures["nina"]
    nina.hp, nina.max_hp = 2, 9
    return game


def test_the_run_line_that_told_a_standing_nina_down_is_refused():
    problems = narrate(RUN_135, nina_at_two(fighting_game()))
    assert has(problems, "Nina is not down: tell a blow and what it did only from the dice the game rolled.")


@pytest.mark.parametrize("text", [RUN_132, RUN_134])
def test_the_other_run_lines_are_not_refused_as_down(text):
    assert not has(narrate(text, nina_at_two(fighting_game())), NOT_DOWN)


DOWN_WORDS = [
    "Nina goes down hard.",
    "Nina went down with a squeak.",
    "Nina's down!",
    "Nina and Roman are down.",
    "Gorp's claws send Nina sprawling, knocked silly.",
    "Nina is knocked out.",
    "Nina is knocked out cold.",
    "Gorp knocks Nina flat.",
    "Nib knocks Nina cold.",
    "Nina is knocked senseless.",
    "Gorp knocks Nina down.",
    "Nina is knocked off her feet.",
    "Nina is out cold.",
    "Nina is down for the count.",
    "Nina misses her next turn.",
    "Nina misses the turn.",
    "Nina falls to the ground.",
    "Nina crumples to the floor.",
    "Nina collapses to the ground.",
]


@pytest.mark.parametrize("text", DOWN_WORDS)
def test_a_standing_figure_told_as_down_in_a_fight_is_refused(text):
    assert has(narrate(text, nina_at_two(fighting_game())), f"Nina {NOT_DOWN}")


PASSES = [
    "Nina goes down the well.",
    "Nina is down the lane, by the barrel.",
    "Gorp is down to his last pie.",
    "Nina goes down into the mine.",
    "Nina sits down on a crate.",
    "Nina ducks down behind the barrel.",
    "Roman looks down at Gorp.",
    "Nina climbs down the ladder.",
    "Roman puts the pie down.",
    "Gorp calms down a little.",
    "Nib backs down, squeaking.",
    "Nib knocks the pie down.",
    "The barrel goes down with a crash.",
    "Nina was down a moment ago, and now she stands.",
    "Nib knocks the pie out of Gorp's claws.",
    "Nina drops to the ground.",  # a figure may choose to drop flat (a dodge): test_dm_lint_down_review.py
]


@pytest.mark.parametrize("text", PASSES)
def test_words_that_only_look_like_down_pass(text):
    assert not has(narrate(text, nina_at_two(fighting_game())), NOT_DOWN)


def test_outside_a_fight_the_words_pass():
    # the aftermath of a lost fight: the heroes were knocked silly, and they are up again by then
    assert not has(narrate(RUN_135, nina_at_two(make_game())), NOT_DOWN)


def test_a_figure_really_down_may_be_told_down():
    game = fighting_game()
    nina = game.figures["nina"]
    nina.hp, nina.down = 0, True
    assert not has(narrate(RUN_135, game), NOT_DOWN)


def test_a_caught_creature_is_left_to_the_capture_rule():
    game = fighting_game()
    game.figures["nib"].status = "caught"
    assert not has(narrate("Nib is down, knocked silly.", game), NOT_DOWN)


def test_contraction_told_as_out_cold_in_a_fight_is_refused():
    assert has(narrate("Roman's out cold.", fighting_game()), f"Roman {NOT_DOWN}")
