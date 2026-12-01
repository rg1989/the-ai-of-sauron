"""The DM's act steal {who, from, item?} (docs/action-panel.md section 5.2): the same stagehand rule as the menu's
Steal, for a player who types it. It ends the steps like a check: the DM is asked again with the RESULT, which says
what was really taken or who caught whom. Real content: Roman beside Maple (her stock: a gooseberry pie)."""

import pytest

from game.dm import acts
from game.dm.acts.base import MAX_CHECKS, Ctx
from game.state.model import Fight, Held
from game.table.refusal import Refused
from tests.rules.boards import Dice
from tests.table.real_world import kinds_of, real_stage

BESIDE_MAPLE = {"roman": "W24", "nina": "V24"}


def do(stage, fields: dict, ctx: Ctx | None = None) -> Ctx:
    ctx = ctx or Ctx(hero="roman")
    acts.apply(stage, "steal", fields, ctx)
    return ctx


def test_a_steal_that_works_ends_the_steps_with_what_was_taken():
    stage = real_stage(Dice(20), BESIDE_MAPLE)
    ctx = do(stage, {"who": "roman", "from": "maple"})
    assert stage.game.figures["roman"].pack[-1] == Held("gooseberry-pie")
    assert ctx.stop and ctx.used and ctx.checks == 1
    assert ctx.result == (
        "Roman sleight of hand 21 vs DC 15: success. "
        "Roman steals the gooseberry pie from Maple Crumbsworth, unnoticed: it is in Roman's pack now."
    )
    assert kinds_of(stage.take()) == ["roll", "give"]


def test_a_steal_that_fails_says_who_caught_whom_and_nothing_moves():
    stage = real_stage(Dice(1), BESIDE_MAPLE)
    ctx = do(stage, {"who": "roman", "from": "maple", "item": "gooseberry-pie"})
    assert ctx.result.endswith(
        "Maple Crumbsworth catches Roman with a hand reaching for the gooseberry pie: nothing was taken."
    )
    assert Held("gooseberry-pie") not in stage.game.figures["roman"].pack


def test_only_the_hero_whose_player_spoke_steals():
    stage = real_stage(Dice(), BESIDE_MAPLE)
    with pytest.raises(Refused, match="Nina steals only when their player says so: only Roman's player spoke."):
        do(stage, {"who": "nina", "from": "maple"})
    with pytest.raises(Refused, match="Only a hero steals."):
        do(stage, {"who": "nib", "from": "maple"})
    assert stage.take() == []


def test_an_engine_ask_cannot_steal():
    with pytest.raises(Refused, match="no steal here"):
        do(real_stage(Dice(), BESIDE_MAPLE), {"who": "roman", "from": "maple"}, Ctx(hero=None))


def test_the_rules_refusals_reach_the_dm():
    stage = real_stage(Dice(), BESIDE_MAPLE)
    with pytest.raises(Refused, match="Folio carries nothing to steal."):
        do(stage, {"who": "roman", "from": "folio"})
    with pytest.raises(Refused, match="has no pie to steal: there is gooseberry-pie"):
        do(stage, {"who": "roman", "from": "maple", "item": "pie"})
    with pytest.raises(Refused, match="is not on the BOARD"):
        do(stage, {"who": "roman", "from": "sauron"})
    stage.game.fight = Fight(order=["roman", "nina", "nib"], move_left=6)
    with pytest.raises(Refused, match="Not in a fight."):
        do(stage, {"who": "roman", "from": "maple"})


def test_a_steal_counts_as_a_check_of_the_answer():
    stage = real_stage(Dice(), BESIDE_MAPLE)
    with pytest.raises(Refused, match="No more checks"):
        do(stage, {"who": "roman", "from": "maple"}, Ctx(hero="roman", checks=MAX_CHECKS))


def test_after_a_steal_no_second_steal_and_no_sleight_of_hand_check_rolls_again():
    """A playtest: a failed steal was rolled again as a Sleight of Hand check in the same answer."""
    stage = real_stage(Dice(1, 10), BESIDE_MAPLE)
    ctx = do(stage, {"who": "roman", "from": "maple"})
    ctx.stop, ctx.result = False, None  # the turn asks the DM again with the RESULT, in the same answer
    with pytest.raises(Refused, match="The steal is rolled: tell its RESULT"):
        do(stage, {"who": "roman", "from": "maple"}, ctx)
    with pytest.raises(Refused, match="The steal is rolled: tell its RESULT"):
        acts.apply(stage, "check", {"who": "roman", "skill": "Sleight of Hand", "dc": 10, "why": "snatch"}, ctx)
    acts.apply(stage, "check", {"who": "roman", "skill": "persuasion", "dc": 10, "why": "sorry"}, ctx)
