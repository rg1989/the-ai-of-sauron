"""A roll beat shows the numbers it was made with (docs/SPEC.md section 5a): the bonus and the AC after the table's
level. Real content: Roman and Nina beside Nib and Gorp in Well Lane; Nib and Gorp hold the book's numbers (AC 12,
claws +2), so story shows AC 7 and claws -3, hard AC 14 and claws +4."""

from game.state.model import Fight
from tests.rules.boards import Dice
from tests.table.real_world import real_stage

ROMAN_FIRST = (10, 5, 5, 5)  # initiative: Roman 11, Nina 7, Nib 7, Gorp 7 (Roman opens anyway)


def roll_of(stage) -> dict:
    return next(e for e in stage.take() if e["kind"] == "roll")


def test_a_heros_roll_beat_shows_the_foes_ac_after_the_level():
    for level, against in (("story", "AC 7"), ("easy", "AC 10"), ("standard", "AC 12"), ("hard", "AC 14")):
        stage = real_stage(Dice(*ROMAN_FIRST, 15, 5))
        stage.game.difficulty = level
        stage.attack("roman", "nib", "quarterstaff")
        roll = roll_of(stage)
        assert roll["against"] == against and roll["bonus"] == 1, level


def test_a_foes_roll_beat_shows_its_bonus_after_the_level_against_the_heros_own_ac():
    for level, bonus in (("story", -3), ("hard", 4)):
        stage = real_stage(Dice(12, 12, 2))  # Nib beside Roman too: pack tactics, two dice; then the damage
        stage.game.difficulty = level
        stage.game.fight = Fight(order=["gorp", "roman", "nina", "nib"], move_left=6)
        stage.attack("gorp", "roman", "claws")
        roll = roll_of(stage)
        assert roll["bonus"] == bonus and roll["total"] == 12 + bonus, level
        assert roll["against"] == f"AC {stage.game.figures['roman'].ac}"


def test_the_snapshot_in_the_beats_shows_the_foes_ac_after_the_level():
    stage = real_stage(Dice(*ROMAN_FIRST, 2))
    stage.game.difficulty = "easy"
    stage.attack("roman", "nib", "quarterstaff")
    shown = stage.take()[-1]["state"]
    assert next(f for f in shown["figures"] if f["id"] == "nib")["ac"] == 10
    assert next(f for f in shown["figures"] if f["id"] == "roman")["ac"] == stage.game.figures["roman"].ac
