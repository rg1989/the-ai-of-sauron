"""The acts that bring things and people: spawn, give, drop, pick_up (contracts section 5, integration section 5).
Real content: Roman and Nina beside Nib and Gorp in Well Lane."""

import pytest

from game.dm import acts
from game.dm.acts.base import Ctx
from game.table.refusal import Refused
from tests.rules.boards import Dice
from tests.table.real_world import real_stage


def do(stage, act: str, fields: dict, ctx: Ctx | None = None) -> Ctx:
    ctx = ctx or Ctx(hero="roman")
    acts.apply(stage, act, fields, ctx)
    return ctx


def test_a_spawned_kobold_stands_on_the_board():
    stage = real_stage()
    ctx = do(stage, "spawn", {"kind": "kobold", "name": "Scratch", "near": "roman", "side": "neutral"})
    assert ctx.spawned == 1 and stage.game.figures["scratch"].status == "here"


def test_at_most_two_spawns_a_reply():
    stage = real_stage()
    ctx = Ctx(hero="roman")
    for name in ("Scratch", "Itch"):
        do(stage, "spawn", {"kind": "kobold", "name": name, "near": "roman", "side": "neutral"}, ctx)
    with pytest.raises(Refused, match="At most 2"):
        do(stage, "spawn", {"kind": "kobold", "name": "Twitch", "near": "roman", "side": "neutral"}, ctx)


def test_giving_nib_sunglasses_is_refused():
    stage = real_stage()
    with pytest.raises(Refused, match="sunglasses"):
        do(stage, "give", {"item": "sunglasses", "from": "narrator", "to": "nib"})
    with pytest.raises(Refused, match="sunglasses"):
        do(stage, "give", {"item": "sunglasses", "from": "maple", "to": "nib"})
    assert stage.take() == []


def test_a_give_from_an_npc_to_the_speaking_hero_in_a_fight_does_not_use_the_action():
    stage = real_stage(Dice(20, 1, 1, 1))
    stage.start_fight(["nib", "gorp"])
    ctx = do(stage, "give", {"item": "pie", "from": "gorp", "to": "roman"})
    assert ctx.used is False
    assert stage.game.figures["roman"].holds["left"].item == "pie"


def test_a_give_from_the_ground():
    stage = real_stage()
    stage.drop("nib", "right")
    do(stage, "give", {"item": "g1", "from": "ground", "to": "roman"})
    assert stage.game.figures["roman"].holds["left"].item == "pie" and stage.game.ground == []


def test_drop_and_pick_up_by_the_speaking_hero():
    stage = real_stage()
    ctx = do(stage, "drop", {"who": "roman", "item": "quarterstaff"})
    ctx = do(stage, "pick_up", {"who": "roman", "item": "g1"}, ctx)
    assert stage.game.figures["roman"].holds["right"].item == "quarterstaff"
    assert ctx.used is False


def test_first_pick_up_and_drop_in_a_fight_are_free_second_pick_up_uses_action():
    stage = real_stage(Dice(20, 1, 1, 1))
    stage.start_fight(["nib", "gorp"])
    ctx = do(stage, "drop", {"who": "roman", "item": "quarterstaff"})
    assert ctx.used is False and stage.game.fight.action_used is False
    ctx = do(stage, "pick_up", {"who": "roman", "item": "g1"}, ctx)
    assert ctx.used is False and stage.game.fight.handled is True and stage.game.fight.action_used is False
    ctx = do(stage, "drop", {"who": "roman", "item": "quarterstaff"}, ctx)
    ctx = do(stage, "pick_up", {"who": "roman", "item": "g2"}, ctx)
    assert ctx.used is True and stage.game.fight.action_used is True


def test_another_heros_things_are_theirs():
    stage = real_stage()
    with pytest.raises(Refused, match="player"):
        do(stage, "drop", {"who": "nina", "item": "dagger"})


def test_a_creature_lets_go_of_a_pie():
    stage = real_stage()
    do(stage, "drop", {"who": "gorp", "item": "pie"})
    assert stage.game.ground[0].item == "pie"
