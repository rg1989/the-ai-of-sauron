import pytest

from game.rules.checks import check, stat_key
from tests.rules.boards import Dice, figure

NINA = {"persuasion": 5, "cha": 3, "dex": 2, "dex save": 4, "sleight_of_hand": 2}


def nina():
    return figure("nina", "A1", checks=dict(NINA))


def test_a_skill_check_adds_the_figures_bonus():
    out = check(nina(), "persuasion", 12, Dice(7))
    assert out["bonus"] == 5 and out["total"] == 12
    assert out["success"] is True
    assert out["kind"] == "check" and out["stat"] == "persuasion" and out["who"] == "nina"


def test_stat_names_are_read_plainly():
    assert stat_key("Persuasion") == "persuasion"
    assert stat_key("Sleight of Hand") == "sleight_of_hand"
    assert stat_key("animal-handling") == "animal_handling"
    assert stat_key("Dexterity") == "dex"
    assert stat_key("CHA") == "cha"
    assert stat_key("Dexterity save") == "dex save"
    assert stat_key("wis saving throw") == "wis save"


@pytest.mark.parametrize("bad", ["juggling", "Dexterity (Stealth)", "thieves' tools", "perceptoin", "luck save"])
def test_an_unknown_stat_raises(bad):
    with pytest.raises(ValueError):
        check(nina(), bad, 10, Dice(10))


def test_a_save_is_a_save():
    out = check(nina(), "Dexterity saving throw", 13, Dice(9))
    assert out["kind"] == "save" and out["bonus"] == 4 and out["success"] is True


def test_a_skill_the_figure_lacks_uses_its_ability():
    out = check(nina(), "deception", 10, Dice(6))
    assert out["bonus"] == 3


def test_a_save_the_figure_lacks_uses_its_ability_and_else_nothing():
    assert check(nina(), "cha save", 10, Dice(6))["bonus"] == 3
    assert check(nina(), "strength", 10, Dice(6))["bonus"] == 0


def test_advantage_and_disadvantage():
    assert check(nina(), "persuasion", 12, Dice(2, 15), adv=True)["natural"] == 15
    assert check(nina(), "persuasion", 12, Dice(2, 15), dis=True)["natural"] == 2
    assert check(nina(), "persuasion", 12, Dice(9), adv=True, dis=True)["rolls"] == [9]


def test_no_natural_twenty_rule_on_checks():
    assert check(nina(), "persuasion", 30, Dice(20))["success"] is False
