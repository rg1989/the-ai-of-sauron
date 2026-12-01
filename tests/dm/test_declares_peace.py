"""A peaceful line is not a blow (churchyard play1, server.log 2652): "I step aside from the door and lower my dagger.
Go, then" was read as Nina's dagger at Lady Sabine and the repair round asked for the attack step. Lowering,
sheathing or dropping a weapon, a refusal or a negation before the verb, an idiom, and a weapon named with no verb of
attack declare nothing; a real blow is still found."""

import pytest

from game.dm.declares import declares_attack, spoken_names
from game.dm.fake import FakeBrain
from game.dm.turn import answer
from tests.dm.test_turn import reply, say
from tests.rules.boards import Dice
from tests.table.real_world import real_content, real_stage

THE_LINE = "I step aside from the door and lower my dagger. Go, then"
SPELLS = ["sacred flame", "healing word"]  # names as the callers pass them; weapons apart
WEAPONS = ["dagger", "thrown dagger", "quarterstaff", "bow", "scimitar"]


@pytest.mark.parametrize(
    "said",
    [
        THE_LINE,
        "I sheathe my sword.",
        "I put my dagger away and raise my empty hands.",
        "I drop my scimitar on the flags.",
        "I will not attack her.",
        "I won't strike a woman who yields.",
        "I refuse to hit him.",
        "Never strike first, my father said.",
        "I stop attacking and listen.",
        "I keep my dagger ready but do not strike.",
        "Rather than attack, I bow to her.",
        "I strike a bargain with Lady Sabine.",
        "Put the bow down, Luca.",
        "I hold my quarterstaff across my chest and wait.",
        "I point my dagger at her and tell her to leave.",
        "Dagger in hand, I listen at the door.",
    ],
)
def test_a_peaceful_line_declares_no_blow(said):
    assert not declares_attack(said, SPELLS, WEAPONS)


@pytest.mark.parametrize(
    "said",
    [
        "I lower my shoulder and charge at the wolf.",
        "I don't wait: I stab him.",
        "I drop my torch and swing my axe at Bartos.",
        "Dagger out, I lunge at the wolf.",
        "Not one step closer! I stab her.",
        "I won't let her go, I attack.",
        "I sheathe my sword and punch Pell.",
        "I hurl my dagger at the grey wolf.",
        "Dagger into her heart!",
        "My quarterstaff against his knees!",
        "I fling the holy water at Sabine.",
        "I dash the holy water full in her face.",
        "Sacred flame on Lady Sabine!",
    ],
)
def test_a_real_blow_is_still_found(said):
    assert declares_attack(said, SPELLS, WEAPONS)


def test_declares_attack_takes_the_names_the_callers_give():
    # declares_attack(said, names, weapons): a spell's name alone declares it, a weapon's alone does not
    assert declares_attack("Sacred flame on Lady Sabine!", ["sacred flame"])
    assert not declares_attack("Dagger in hand, I wait.", [], ["dagger"])
    assert declares_attack("Dagger at the wolf!", [], ["dagger"])


def test_spoken_names_parts_spells_from_weapons():
    nina = real_stage().game.figures["nina"]
    names, weapons = spoken_names(nina.attacks)
    assert "sacred flame" in names and "Bardic Inspiration" in names
    assert "dagger" in weapons and "thrown dagger" in weapons and "dagger" not in names


def test_the_churchyard_line_asks_for_no_attack_step_in_a_fight():
    stage = real_stage(Dice(1, 20, 1, 1, 3, 3))
    stage.start_fight(["nib", "gorp"])
    stage.take()
    stage.game.fight.at = stage.game.fight.order.index("nina")
    brain = FakeBrain(reply(say("narrator", "Nina steps aside."), uses_action=True))
    answer(stage, real_content(), brain, "nina", "I step aside from Gorp and lower my dagger. Go, then")
    assert len(brain.calls) == 1


def test_a_dagger_blow_told_by_the_player_is_still_asked_for():
    stage = real_stage(Dice(1, 20, 1, 1, 3, 3))
    stage.start_fight(["nib", "gorp"])
    stage.take()
    stage.game.fight.at = stage.game.fight.order.index("nina")
    brain = FakeBrain(
        reply(say("narrator", "Nina steps in."), uses_action=True),
        reply(say("narrator", "Nina steps in."), uses_action=True),
    )
    answer(stage, real_content(), brain, "nina", "I stab Gorp with my dagger.")
    assert '"attack": "dagger"' in brain.calls[1][1]
