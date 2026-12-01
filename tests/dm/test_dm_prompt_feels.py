"""The DM reads how each person here feels about the party (docs/decisions.md section 5)."""

from game.dm.prompt import turn_prompt
from tests.dm.fixtures import CONTENT, make_game


def test_the_turn_prompt_shows_each_view_of_a_figure_in_sight():
    game = make_game()
    game.figures["nib"].feels = 1
    game.figures["gorp"].feels = 4
    text = turn_prompt(game, CONTENT, ("roman", "Hello"))
    assert "FEELINGS" in text
    assert "- Nib feels: dislikes the party" in text
    assert "- Gorp feels: loves the party" in text


def test_no_view_no_feelings_part():
    game = make_game()
    assert "FEELINGS" not in turn_prompt(game, CONTENT, ("roman", "Hello"))


def test_every_step_has_its_words():
    game = make_game()
    for value, words in enumerate(["hates", "dislikes", "neutral about", "likes", "loves"]):
        game.figures["nib"].feels = value
        assert f"- Nib feels: {words} the party" in turn_prompt(game, CONTENT, ("roman", "Hello"))
