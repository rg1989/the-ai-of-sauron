"""Initiative is a Dexterity check (SRD 5.2.1): a halfling's Luck rerolls a 1, armour the hero is not trained in
gives disadvantage, and the fight's first turn cue says so in its notes."""

from game.rules import fight
from game.rules.sheets import refresh
from game.state.model import Held
from tests.rules.boards import Dice
from tests.rules.test_casting import board
from tests.table.real_world import real_content, real_stage


def test_a_halfling_rolls_a_1_for_initiative_again():
    game, content = board({"tansy-tumbletoe": "L23", "nina": "B2"})
    notes = []
    started = fight.start(game, content, ["nib"], Dice(1, 14, 10, 10), notes=notes)
    tansy = game.figures["tansy-tumbletoe"]
    assert started.inits["tansy-tumbletoe"] == 14 + tansy.init
    assert "Tansy Tumbletoe: Luck: a 1 for initiative, rolled again" in notes


def test_untrained_armour_gives_initiative_disadvantage():
    game, content = board({"roman": "L23", "nina": "B2"})
    roman = game.figures["roman"]
    roman.wears = {"body": Held("chain-mail")}
    refresh(game, content, roman)
    notes = []
    started = fight.start(game, content, ["nib"], Dice(18, 3, 10, 10), notes=notes)
    assert started.inits["roman"] == 3 + roman.init
    assert "Roman: initiative with disadvantage (untrained in the chain mail)" in notes


def test_the_first_turn_cue_carries_the_initiative_notes():
    stage = real_stage(Dice(1, 14, 10, 10), {"tansy-tumbletoe": "L23", "nina": "B2"})
    stage.start_fight(["nib"])
    (cue,) = (e for e in stage.take() if e.get("cue") == "turn")
    assert cue["notes"] == ["Tansy Tumbletoe: Luck: a 1 for initiative, rolled again"]
    assert real_content()
