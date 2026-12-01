"""A mature act has only adults, and the DM may not say otherwise (churchyard play1: the DM had a character say "one
pale child at a time" although the act forbids children). In a mature act a say, by anyone, that holds a child word
of game/content/check_adults.py is refused with the reason; outside one nothing changes. A player's own words are
never linted."""

from dataclasses import replace

import pytest

from game.dm.lint import lint
from game.dm.reply import Say
from tests.dm.fixtures import CONTENT, has, make_game

MATURE = replace(CONTENT, act=replace(CONTENT.act, rating="mature"))
REASON = "every character in this story is an adult"


@pytest.mark.parametrize(
    "by, text",
    [
        ("narrator", "It takes them one pale child at a time."),
        ("nib", "The children of this village sleep badly."),
        ("gorp", "Mind the girl by the fire."),
        ("narrator", "A boy runs past the well."),
        ("narrator", "Teenagers laugh somewhere."),
    ],
)
def test_a_child_word_is_refused_in_a_mature_act(by, text):
    problems = lint(Say(by, text), make_game(), MATURE)
    assert has(problems, REASON)


def test_the_word_is_named_in_the_reason():
    problems = lint(Say("narrator", "It takes them one pale child at a time."), make_game(), MATURE)
    assert any("'child'" in p for p in problems)


def test_adults_pass_in_a_mature_act():
    assert not has(lint(Say("narrator", "The young woman by the fire looks up."), make_game(), MATURE), REASON)
    assert not has(lint(Say("narrator", "Seven winters ago the mill burned."), make_game(), MATURE), REASON)


def test_outside_a_mature_act_nothing_changes():
    assert not has(lint(Say("narrator", "It takes them one pale child at a time."), make_game(), CONTENT), REASON)


def test_a_players_own_words_are_never_linted():
    assert lint(Say("roman", "We are no children."), make_game(), MATURE, spoken_by_player="roman") == []


@pytest.mark.parametrize(
    "text",
    [
        "He flashes a boyish grin across the fire.",
        "That is a childish excuse, my lord.",
        "A girlish laugh echoes from the gallery.",
    ],
)
def test_adult_personality_adjectives_pass_in_runtime_dialogue(text):
    assert not has(lint(Say("narrator", text), make_game(), MATURE), REASON)
