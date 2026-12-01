import random

import pytest

from game.rules import dice
from tests.rules.boards import Dice


def test_roll_adds_the_bonus_to_the_dice():
    out = dice.roll("2d6+3", Dice(4, 5))
    assert out == {"expr": "2d6+3", "rolls": [4, 5], "bonus": 3, "total": 12}


def test_roll_reads_minus_a_bare_die_and_a_flat_number():
    assert dice.roll("1d20-1", Dice(1))["total"] == 0
    assert dice.roll("d4", Dice(3)) == {"expr": "d4", "rolls": [3], "bonus": 0, "total": 3}
    assert dice.roll("1d4-3", Dice(1))["total"] == 0  # never below zero
    assert dice.roll("5", Dice()) == {"expr": "5", "rolls": [], "bonus": 5, "total": 5}


def test_a_crit_doubles_the_dice_not_the_bonus():
    out = dice.roll("1d6+3", Dice(4, 6), crit=True)
    assert out["rolls"] == [4, 6]
    assert out["total"] == 13


@pytest.mark.parametrize("bad", ["", "2d", "d", "1d6+1d4", "fireball", "0d6", "1d1", "51d6"])
def test_a_bad_expression_raises(bad):
    with pytest.raises(ValueError):
        dice.roll(bad, Dice())


def test_d20_takes_the_higher_with_advantage_and_the_lower_with_disadvantage():
    assert dice.d20(Dice(5, 17), adv=True) == (17, [5, 17])
    assert dice.d20(Dice(5, 17), dis=True) == (5, [5, 17])
    assert dice.d20(Dice(11)) == (11, [11])


def test_advantage_and_disadvantage_together_roll_one_die():
    assert dice.d20(Dice(9), adv=True, dis=True) == (9, [9])


def test_check_succeeds_on_meeting_the_dc():
    out = dice.check(3, 12, Dice(9))
    assert out["natural"] == 9
    assert out["total"] == 12
    assert out["success"] is True
    assert dice.check(3, 12, Dice(8))["success"] is False


def test_check_has_no_natural_twenty_rule():
    assert dice.check(0, 25, Dice(20))["success"] is False
    assert dice.check(10, 5, Dice(1))["success"] is True


def test_attack_hits_on_meeting_the_ac_and_rolls_damage():
    out = dice.attack_roll(4, "1d4+2", 12, Dice(8, 3))
    assert out["hit"] is True
    assert out["crit"] is False
    assert out["total"] == 12
    assert out["damage"]["total"] == 5


def test_attack_miss_has_no_damage():
    out = dice.attack_roll(4, "1d4+2", 12, Dice(7))
    assert out["hit"] is False
    assert out["damage"] is None


def test_natural_twenty_always_hits_and_crits():
    out = dice.attack_roll(0, "1d6+3", 30, Dice(20, 4, 6))
    assert out["hit"] is True
    assert out["crit"] is True
    assert out["damage"]["rolls"] == [4, 6]
    assert out["damage"]["total"] == 13


def test_natural_one_always_misses():
    out = dice.attack_roll(30, "1d6", 5, Dice(1))
    assert out["hit"] is False
    assert out["crit"] is False


def test_attack_with_advantage_keeps_the_higher_die():
    out = dice.attack_roll(0, "1d4", 15, Dice(3, 16, 2), adv=True)
    assert out["rolls"] == [3, 16]
    assert out["natural"] == 16
    assert out["hit"] is True


def test_crit_on_nineteen_when_asked():
    assert dice.attack_roll(0, "1d4", 30, Dice(19, 1, 1), crit_on=19)["crit"] is True


def test_the_default_rng_is_the_system_random():
    assert isinstance(dice.RNG, random.SystemRandom)
    assert 1 <= dice.d20()[0] <= 20


def test_a_hit_may_do_no_damage_but_never_less():
    """SRD 5.2.1 Damage Rolls: a penalty may bring the damage to 0, never below. (play-1 [290]'s hit for nothing,
    told as "entirely unbothered", is now said in words: game/rules/harm.py's "takes no damage".)"""
    totals = set()
    for seed in range(200):
        found = dice.attack_roll(10, "1d4-4", 1, random.Random(seed))
        if found["hit"]:
            totals.add(found["damage"]["total"])
    assert min(totals) == 0  # a critical hit doubles the die: it may still do some
