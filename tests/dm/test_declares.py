"""The player's own words decide an attack (the old game's declares_attack, dm/game/dm_reply.py): a shout, a
question or an idiom is talk, and the attack act refuses a blow the player did not declare."""

import pytest

from game.dm import acts
from game.dm.acts.base import Ctx
from game.dm.declares import declares_attack
from game.table.refusal import Refused
from tests.rules.boards import Dice
from tests.table.real_world import real_stage


@pytest.mark.parametrize(
    "said",
    [
        "I attack Nib",
        "I hit Gorp with my staff",
        "Roman casts fire bolt at Nib",
        "I throw my pie at Gorp!",
        "I shoot Nib",
        "I charge at the kobold",
        "Nina stabs Gorp. Then she laughs.",
        "I slice Gorp across the snout.",
        "I kill the wolf.",
        "I chop at the brute.",
        "I knock Nib out.",
        "I do not hesitate to stab him.",
        "Without hesitation I stab him.",
    ],
)
def test_a_declared_blow_is_an_attack(said):
    assert declares_attack(said)


@pytest.mark.parametrize(
    "said",
    [
        "Oi! Drop those pies!",
        "Can I hit her from here?",
        "How many hit points does Nib have?",
        "Who is in charge here?",
        "No charge, friend.",
        "Before I shoot, what does Nib say?",
        "I ask Gorp to give the pie back",
        "I use the key on the door.",
        "I use my lockpicks on the chest.",
        "I kick the door open.",
        "I want a slice of pie.",
        "",
    ],
)
def test_talk_questions_and_idioms_are_not_an_attack(said):
    assert not declares_attack(said)


def test_the_attack_act_refuses_a_blow_the_player_did_not_declare():
    stage = real_stage(Dice(10, 5, 5, 5, 15, 5))
    with pytest.raises(Refused, match="did not say they attack"):
        acts.apply(stage, "attack", {"by": "roman", "target": "nib"}, Ctx(hero="roman", said="Oi! Drop those pies!"))
    assert stage.game.fight is None


def test_the_attack_act_keeps_a_declared_blow():
    stage = real_stage(Dice(10, 5, 5, 5, 15, 5))
    ctx = Ctx(hero="roman", said="I whack Nib with my staff, I attack him")
    acts.apply(stage, "attack", {"by": "roman", "target": "nib"}, ctx)
    assert ctx.used and stage.game.fight is not None


@pytest.mark.parametrize("said", ["I cast healing word on Nina", "Roman uses magic missile on Gorp", "I heal Nina"])
def test_a_spell_on_someone_is_declared_too(said):
    assert declares_attack(said)


def test_naming_one_of_the_heros_own_spells_declares_it():
    assert declares_attack("Magic missile at Gorp!", ["fire bolt", "magic missile"])
    assert not declares_attack("Is magic missile good against Gorp?", ["magic missile"])
