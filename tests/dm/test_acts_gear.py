"""The DM's equip and stow acts (docs/heroes.md section 3): "I draw my dagger", "I sheathe my sword". Only for the
hero whose player spoke; the equip cue shows it; in a fight the act that spends the action uses it."""

import pytest

from game.dm import acts
from game.dm.acts.base import Ctx
from game.state.model import Fight, Held
from game.table.refusal import Refused
from tests.table.real_world import kinds_of, real_stage


def test_equip_draws_the_dagger_for_the_hero_who_spoke():
    stage = real_stage()
    acts.apply(stage, "equip", {"who": "roman", "item": "dagger", "slot": "left"}, Ctx(hero="roman"))
    assert stage.game.figures["roman"].holds["left"] == Held("dagger")
    assert kinds_of(stage.take()) == ["equip"]


def test_another_heroes_gear_is_refused():
    stage = real_stage()
    with pytest.raises(Refused, match="only when their player says so"):
        acts.apply(stage, "stow", {"who": "nina", "item": "dagger"}, Ctx(hero="roman"))


def test_a_second_stow_in_a_fight_uses_the_action():
    stage = real_stage()
    stage.game.fight = Fight(order=["roman", "nib"], move_left=7)
    ctx = Ctx(hero="roman")
    acts.apply(stage, "stow", {"who": "roman", "item": "right"}, ctx)
    assert not ctx.used
    acts.apply(stage, "equip", {"who": "roman", "item": "dagger"}, ctx)
    assert ctx.used and stage.game.fight.action_used
