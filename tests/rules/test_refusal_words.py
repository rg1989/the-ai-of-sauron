"""Every refusal a player can meet in the hero commands is a full sentence a player can read: no ids, no "object",
no "list" (task D of the fix round). Real content."""

from game.rules import gear, levels, picks, rest, spell_rest
from tests.table.real_world import real_content, real_game


def test_level_up_refusals_speak_in_words():
    game = real_game({"nina": "B2", "roman": "B3"})
    nina = game.sheets.setdefault("nina", dict(real_content().heroes["nina"]))
    levels.level_up(nina, real_content())
    assert picks.answer(nina, real_content(), ["insight"]) == "Answer each choice of the level-up."
    assert picks.answer(nina, real_content(), {"asi": {"cha": 2}}) == "That is not a choice of this level-up."
    wrong = picks.answer(nina, real_content(), {"expertise": ["insight", "sleight-of-hand"]})
    assert wrong == "Expertise: sleight of hand is not one of the choices."


def test_prepare_and_gear_refusals_speak_in_words():
    game = real_game({"roman": "B2", "nina": "B3"})
    rest.begin(game, real_content(), "long")
    twice = spell_rest.prepare(game, real_content(), game.figures["roman"], ["shield", "shield"])
    assert twice == "Choose each prepared spell once."
    where = gear.equip(game, real_content(), game.figures["roman"], "dagger", "head")
    assert where == "A thing goes in the right hand, the left hand or on the body."
