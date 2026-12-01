"""The acts of a fight and the dice: attack, check, fight, catch (contracts section 5, integration sections 5, 9).
Real content: Roman and Nina beside Nib and Gorp in Well Lane."""

import pytest

from game.dm import acts
from game.dm.acts.base import Ctx
from game.table.refusal import Refused
from tests.rules.boards import Dice
from tests.table.real_world import real_stage

ROMAN_FIRST = (10, 5, 5, 5)


def do(stage, act: str, fields: dict, ctx: Ctx | None = None) -> Ctx:
    ctx = ctx or Ctx(hero="roman")
    acts.apply(stage, act, fields, ctx)
    return ctx


def test_the_speaking_hero_attacks_and_it_uses_the_action():
    stage = real_stage(Dice(*ROMAN_FIRST, 15, 5))
    ctx = do(stage, "attack", {"by": "roman", "target": "nib"})
    assert ctx.used is True and stage.game.fight is not None


def test_only_the_speaking_hero_attacks():
    stage = real_stage(Dice(*ROMAN_FIRST))
    with pytest.raises(Refused, match="creatures attack by code"):
        do(stage, "attack", {"by": "gorp", "target": "roman"})
    with pytest.raises(Refused, match="Only Roman"):
        do(stage, "attack", {"by": "nina", "target": "nib"})


def test_a_check_rolls_ends_the_steps_and_keeps_the_result():
    stage = real_stage(Dice(10))
    ctx = do(stage, "check", {"who": "nina", "skill": "persuasion", "dc": 12, "why": "talk"}, Ctx(hero="nina"))
    assert ctx.result == "Nina persuasion 15 vs DC 12: success."
    assert ctx.stop and ctx.checks == 1 and ctx.used is True


def test_the_dc_is_held_between_5_and_25():
    stage = real_stage(Dice(10))
    ctx = do(stage, "check", {"who": "nina", "skill": "persuasion", "dc": 40, "why": "talk"})
    assert ctx.result.endswith("vs DC 25: failure.")


def test_no_more_than_two_checks_an_answer():
    stage = real_stage(Dice(10))
    with pytest.raises(Refused, match="No more checks"):
        do(stage, "check", {"who": "nina", "skill": "persuasion", "dc": 12, "why": "talk"}, Ctx(hero="nina", checks=2))


def test_a_check_is_for_a_hero():
    with pytest.raises(Refused, match="hero"):
        do(real_stage(Dice(10)), "check", {"who": "nib", "skill": "stealth", "dc": 12, "why": "hide"})


def test_a_fight_takes_the_named_foes_and_every_standing_hero():
    stage = real_stage(Dice(*ROMAN_FIRST))
    do(stage, "fight", {"with": ["nib", "gorp", "roman"]})
    assert set(stage.game.fight.order) == {"roman", "nina", "nib", "gorp"}
    with pytest.raises(Refused, match="already"):
        do(stage, "fight", {"with": ["nib"]})


def test_a_befriend_catch_bursts_gorp_and_adds_the_kobold_page_once():
    stage = real_stage()
    ctx = do(stage, "catch", {"who": "gorp", "how": "befriend"})
    do(stage, "catch", {"who": "nib", "how": "trick"}, ctx)
    assert stage.game.pages == ["kobold"] and ctx.used is True
    assert stage.game.figures["gorp"].status == "caught"


def test_a_beat_catch_happens_by_damage_and_the_companion_is_never_caught():
    stage = real_stage()
    with pytest.raises(Refused, match="attack"):
        do(stage, "catch", {"who": "gorp", "how": "beat"})
    with pytest.raises(Refused, match="Folio"):
        do(stage, "catch", {"who": "folio", "how": "befriend"})
    with pytest.raises(Refused, match="hero"):
        do(stage, "catch", {"who": "nina", "how": "trick"})
