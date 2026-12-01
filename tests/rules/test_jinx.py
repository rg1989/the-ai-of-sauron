"""A jinx (docs/notes/patience-design.md section 3): a mishap makes a hero's next JINX_ROLLS d20 rolls (attacks,
checks, saves) at a disadvantage, each roll saying why in its notes, and it ends after them. Real content."""

from game.rules import fight, jinx, saves
from game.rules.attack import resolve
from game.state.model import Fight
from tests.rules.boards import Dice
from tests.table.real_world import real_content, real_game, real_stage


def fighting(order, heroes=None):
    game = real_game(heroes)
    game.fight = Fight(order=list(order))
    fight.begin_turn(game)
    game.difficulty = "standard"
    return game, real_content()


def test_a_jinxed_heros_attack_has_disadvantage_and_says_why():
    game, content = fighting(["nina", "roman", "nib", "gorp"], {"roman": "L23", "nina": "J22"})
    game.jinxed = {"nina": 3}
    blow = resolve(game, content, "nina", "nib", "dagger", Dice(16, 4, 2))
    assert blow["dis"] and jinx.NOTE in blow["notes"]
    assert blow["roll"]["natural"] == 4  # the lower of the two dice
    assert game.jinxed == {"nina": 2}


def test_a_jinxed_heros_save_has_disadvantage_and_uses_one_roll():
    game, content = fighting(["nib", "roman", "nina", "gorp"])
    game.jinxed = {"roman": 1}
    out = saves.save(game, content, game.figures["roman"], "con", 10, Dice(17, 3))
    assert out["dis"] and jinx.NOTE in out["notes"]
    assert game.jinxed == {}  # the last roll: the jinx is over
    out = saves.save(game, content, game.figures["roman"], "con", 10, Dice(17))
    assert not out["dis"] and jinx.NOTE not in out["notes"]


def test_a_jinxed_heros_check_has_disadvantage_and_the_jinx_ends_after_three_rolls():
    stage = real_stage(Dice(15, 4, 15, 4, 15, 4, 15))
    stage.game.jinxed = {"roman": 3}
    for left in (2, 1, 0):
        stage.check("roman", "athletics", 10)
        roll = next(e for e in stage.take() if e["kind"] == "roll")
        assert roll["dice"] == [15, 4] and roll["notes"] == [jinx.NOTE]
        assert stage.game.jinxed.get("roman", 0) == left
    stage.check("roman", "athletics", 10)
    roll = next(e for e in stage.take() if e["kind"] == "roll")
    assert roll["dice"] == [15] and "notes" not in roll


def test_another_heros_rolls_are_untouched():
    stage = real_stage(Dice(15))
    stage.game.jinxed = {"roman": 3}
    stage.check("nina", "athletics", 10)
    roll = next(e for e in stage.take() if e["kind"] == "roll")
    assert roll["dice"] == [15] and stage.game.jinxed == {"roman": 3}
