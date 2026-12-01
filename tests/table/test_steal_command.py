"""The menu's Steal (POST /api/steal {seat, target}, docs/action-panel.md section 5.2): the seat's owner, the floor
open, outside a fight; the stagehand's steal rule; then the DM is told the true outcome and narrates it (an engine
ask, as after a blow: no act but an emote). A refusal is the player's toast and changes nothing."""

import pytest

from game.server.http import COMMANDS
from game.state.model import Fight, Held
from game.table import stealing
from game.table.errors import Refused
from tests.table.real_world import real_game
from tests.table.tables import HOST, close, make_table

P2 = type(HOST)("p2", "")


@pytest.fixture
def table(tmp_path):
    made = make_table(tmp_path)
    made.game = real_game({"roman": "W24", "nina": "B2"})  # Roman beside Maple (X24)
    made.subscribe(HOST)
    made.subscribe(P2)
    yield made
    close(made)


def deft(table, bonus: int) -> None:
    table.game.figures["roman"].checks["sleight_of_hand"] = bonus


def test_a_steal_that_works_puts_the_pie_in_the_pack_and_tells_the_dm(table):
    deft(table, 30)
    table.command(HOST, "steal", {"seat": 1, "target": "maple"})
    assert table.idle(10)
    assert table.game.figures["roman"].pack[-1] == Held("gooseberry-pie")
    told = [user for _, user in table.brain.calls]
    assert any("Roman steals the gooseberry pie from Maple Crumbsworth, unnoticed" in user for user in told)


def test_a_steal_that_fails_moves_nothing_and_the_dm_is_told_who_caught_whom(table):
    deft(table, -30)
    before = list(table.game.figures["roman"].pack)
    table.command(HOST, "steal", {"seat": 1, "target": "maple"})
    assert table.idle(10)
    assert table.game.figures["roman"].pack == before
    told = [user for _, user in table.brain.calls]
    assert any("Maple Crumbsworth catches Roman" in user and "nothing was taken" in user for user in told)


def test_only_the_seats_owner_steals(table):
    with pytest.raises(Refused) as refused:
        table.command(P2, "steal", {"seat": 1, "target": "maple"})
    assert refused.value.status == 403


def test_nothing_to_take_is_a_refusal_with_no_roll(table):
    v = table.game.v
    with pytest.raises(Refused) as refused:
        table.command(HOST, "steal", {"seat": 1, "target": "folio"})
    assert (refused.value.status, refused.value.reason) == (409, "Folio carries nothing to steal.")
    assert table.game.v == v and table.brain.calls == []


def test_not_in_a_fight(table):
    table.game.fight = Fight(order=["roman", "nina", "nib"], move_left=6)
    with pytest.raises(Refused) as refused:
        table.command(HOST, "steal", {"seat": 1, "target": "maple"})
    assert (refused.value.status, refused.value.reason) == (409, "Not in a fight.")


def test_a_missing_target_is_bad_input(table):
    with pytest.raises(Refused) as refused:
        table.command(HOST, "steal", {"seat": 1})
    assert refused.value.status == 400


def test_the_route_is_a_command():
    assert "steal" in COMMANDS


def test_the_ask_tells_the_outcome_and_holds_the_dm_to_it():
    game = real_game({"roman": "W24", "nina": "B2"})
    won = {"ok": True, "by": "roman", "target": "maple", "item": "gooseberry-pie", "name": "gooseberry pie"}
    ask, plain = stealing.told(game, {**won, "fact": "Roman steals the gooseberry pie from Maple, unnoticed."})
    assert ask.startswith("Roman steals the gooseberry pie from Maple, unnoticed.")
    assert "no do step" in ask and "Name nothing else as taken" in ask
    assert plain == ["Roman slips the gooseberry pie away, unnoticed."]
    lost = {**won, "ok": False, "fact": "Maple catches Roman with a hand reaching for the gooseberry pie."}
    ask, plain = stealing.told(game, lost)
    assert "what Maple Crumbsworth does now" in ask and "Nothing was taken" in ask
    assert plain == ["Maple Crumbsworth catches Roman at it!"]
