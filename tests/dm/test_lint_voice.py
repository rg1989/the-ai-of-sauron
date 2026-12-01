"""A figure that has no words is given none (game/dm/lint_voice.py): a person's or a kind's `voice_of` is "none" (a
beast: no say at all; the narrator tells its sounds) or "few" (one of the dead: a say of at most four words)."""

from dataclasses import replace

from game.dm.lint import lint
from game.dm.reply import Say
from tests.dm.fixtures import CONTENT, PEOPLE, make_game, spoken


def voiced(nib: str = "", kobold: str = ""):
    people = {**CONTENT.act.people, "nib": replace(PEOPLE["nib"], voice_of=nib)}
    kinds = {**CONTENT.kinds, "kobold": {**CONTENT.kinds["kobold"], "voice_of": kobold}}
    return replace(CONTENT, act=replace(CONTENT.act, people=people), kinds=kinds)


def says(by: str, text: str, content) -> list[str]:
    return lint(Say(by, text), make_game(), content)


def test_a_figure_with_no_words_has_no_say():
    problems = says("nib", "Grr.", voiced(nib="none"))
    assert problems == ["Nib has no words: give Nib no say at all; the narrator tells the sounds Nib makes."]


def test_one_of_few_words_says_four_at_most():
    content = voiced(nib="few")
    assert says("nib", "Tomas... Tomas...", content) == []
    assert says("nib", "Give it back, now!", content) == []
    problems = says("nib", "Give me the pie right now.", content)
    assert problems == [
        "Nib has only a few words: a say by Nib is four words at most (as 'Tomas... Tomas...'); the narrator tells "
        "the rest."
    ]


def test_a_kind_gives_its_voice_to_a_figure_of_it():
    content = voiced(kobold="none")
    assert says("gorp", "Sorry, sorry.", content)  # Gorp is a kobold of the act with no voice of his own
    assert says("nib", "Mine!", voiced(nib="few", kobold="none")) == []  # his own comes first


def test_the_narrator_and_a_figure_with_words_pass():
    content = voiced(nib="none")
    assert says("narrator", "Nib growls and bares his teeth.", content) == []
    assert spoken("gorp", "Sorry, sorry, so very sorry about the pies.") == []
