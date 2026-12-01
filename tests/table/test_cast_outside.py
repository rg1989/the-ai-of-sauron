"""Casting outside a fight (the sheet's Cast button: POST /api/attack {seat, attack, target, slot?} with no fight on):
every heal or buff spell and every feature aimed at a friend or oneself is taken, a slot or a use is spent and the
heal or feature cue plays, with no fight opened; an attack or save spell at a friend is refused in words, and in a
fight one at somebody who is not a foe. Real content, Well Lane."""

import pytest

from game.state.model import Fight
from game.table.refusal import Refused
from tests.rules.boards import Dice
from tests.table.real_world import kinds_of, real_stage


def _hurt(stage, *heroes):
    for hero in heroes:
        stage.game.figures[hero].hp = 1


def test_healing_word_outside_a_fight_spends_a_slot_and_plays_the_heal_cue():
    stage = real_stage(Dice(3, 3), {"nina": "J23", "roman": "J24"})
    _hurt(stage, "roman")
    stage.attack("nina", "roman", "healing-word")
    assert stage.game.fight is None and stage.game.sheets["nina"]["spent"]["slots"] == {"1": 1}
    assert "heal" in kinds_of(stage.take())


def test_shield_of_faith_and_mage_armor_outside_a_fight_land_as_feature_cues():
    stage = real_stage(Dice(), {"sister-marigold-sunbeam": "J23", "roman": "J24"})
    stage.attack("sister-marigold-sunbeam", "roman", "shield-of-faith", slot=1)
    stage.attack("roman", "roman", "mage-armor")
    events = stage.take()
    assert stage.game.fight is None and kinds_of(events).count("feature") == 2
    assert [e["name"] for e in events if e.get("cue") == "feature"] == ["Shield of Faith", "Mage Armor"]


def test_second_wind_and_lay_on_hands_outside_a_fight():
    stage = real_stage(Dice(5), {"dottie-ironmuffin": "J23", "vex-brimbuckle": "J24", "nina": "J25"})
    _hurt(stage, "dottie-ironmuffin", "nina")
    stage.attack("dottie-ironmuffin", "dottie-ironmuffin", "second-wind")
    stage.attack("vex-brimbuckle", "nina", "lay-on-hands")
    heals = [e for e in stage.take() if e.get("cue") == "heal"]
    assert [h["who"] for h in heals] == ["dottie-ironmuffin", "nina"] and stage.game.fight is None


def test_an_attack_or_save_spell_at_a_friend_is_refused_in_words():
    stage = real_stage(Dice(), {"roman": "J23", "nina": "J24"})
    with pytest.raises(Refused, match="Nina is on Roman's side."):
        stage.attack("roman", "nina", "fire-bolt")
    with pytest.raises(Refused, match="Roman is on Nina's side."):
        stage.attack("nina", "roman", "vicious-mockery")
    assert stage.game.fight is None and stage.game.sheets.get("roman", {}).get("spent", {}).get("slots") in (None, {})


def test_in_a_fight_a_spell_at_somebody_who_is_not_a_foe_is_refused():
    stage = real_stage(Dice(), {"nina": "W23", "roman": "J24"})
    stage.game.fight = Fight(order=["nina", "roman", "nib", "gorp"], move_left=6)
    with pytest.raises(Refused, match="Maple Crumbsworth is not Nina's foe."):
        stage.attack("nina", "maple", "vicious-mockery")
