"""A check's price of armour (SRD 5.2.1 Armor table): chain mail gives disadvantage on Dexterity (Stealth) checks."""

from tests.rules.boards import Dice
from tests.table.real_world import real_stage

PARTY = {"dottie-ironmuffin": "L23", "nina": "J23"}


def _roll(stage):
    return next(e for e in stage.take() if e["kind"] == "roll")


def test_stealth_in_chain_mail_rolls_two_dice_and_keeps_the_lower():
    stage = real_stage(Dice(15, 4), PARTY)
    stage.check("dottie-ironmuffin", "stealth", 10, "sneak past")
    roll = _roll(stage)
    assert roll["dice"] == [15, 4] and roll["total"] == 4 + roll["bonus"]
    assert roll["notes"] == ["Chain mail: disadvantage on Stealth"]


def test_other_checks_in_chain_mail_and_stealth_in_leather_roll_one_die():
    stage = real_stage(Dice(15, 15), PARTY)
    stage.check("dottie-ironmuffin", "athletics", 10)
    assert _roll(stage)["dice"] == [15]
    stage.check("nina", "stealth", 10)
    roll = _roll(stage)
    assert roll["dice"] == [15] and "notes" not in roll
