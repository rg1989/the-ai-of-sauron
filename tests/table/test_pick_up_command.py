"""A click on a thing lying on the ground beside my hero picks it up (POST /api/pick_up {seat, item}): no DM call;
a pie farther away is walked up to first outside a fight; in a fight it must lie beside the hero (a free object
interaction: the action stays)."""

import pytest

from game.state.model import Fight, GroundItem, Held
from game.table.errors import Refused
from tests.table.real_world import real_game
from tests.table.tables import HOST, close, make_table

P2 = type(HOST)("p2", "")


@pytest.fixture
def table(tmp_path):
    made = make_table(tmp_path)
    made.game = real_game({"roman": "T22", "nina": "J23"})
    made.game.figures["nib"].cell = (40, 30)
    made.game.figures["gorp"].cell = (42, 30)
    made.subscribe(HOST)
    made.subscribe(P2)
    yield made
    close(made)


def lay(table, cell, gid="g1"):
    table.game.ground.append(GroundItem(id=gid, item="pie", zone="thimblewick", cell=cell))


def test_a_pie_beside_my_hero_goes_into_a_free_hand(table):
    lay(table, (20, 21))
    table.game.figures["roman"].holds.pop("left", None)
    table.command(HOST, "pick_up", {"seat": 1, "item": "g1"})
    roman = table.game.figures["roman"]
    assert Held("pie") in roman.holds.values() or Held("pie") in roman.pack
    assert table.game.ground == []
    assert not table.director.busy() and table.floor.view()["open"]


def test_a_pie_farther_away_is_walked_up_to_first_outside_a_fight(table):
    lay(table, (25, 22))
    table.command(HOST, "pick_up", {"seat": 1, "item": "g1"})
    roman = table.game.figures["roman"]
    assert max(abs(roman.cell[0] - 25), abs(roman.cell[1] - 22)) <= 1
    assert table.game.ground == []


def test_in_a_fight_the_pie_must_lie_beside_the_hero_and_the_action_stays(table):
    lay(table, (25, 22))
    lay(table, (20, 22), "g2")
    table.game.fight = Fight(order=["roman", "nina", "nib"], move_left=6)
    with pytest.raises(Refused) as refused:
        table.command(HOST, "pick_up", {"seat": 1, "item": "g1"})
    assert refused.value.status == 409 and "beside" in refused.value.reason
    table.command(HOST, "pick_up", {"seat": 1, "item": "g2"})
    assert [g.id for g in table.game.ground] == ["g1"]
    assert table.game.fight.action_used is False


def test_an_unknown_thing_is_refused(table):
    with pytest.raises(Refused) as refused:
        table.command(HOST, "pick_up", {"seat": 1, "item": "g9"})
    assert refused.value.status == 400


def test_in_a_fight_a_pick_up_is_the_free_interaction_a_second_takes_the_action_a_third_is_refused(table):
    """SRD 5.2.1 Interacting with Things: one object for free during the turn; another needs the action."""
    for gid in ("g1", "g2", "g3"):
        lay(table, (20, 22), gid)
    table.game.fight = Fight(order=["roman", "nina", "nib"], move_left=6)
    table.command(HOST, "pick_up", {"seat": 1, "item": "g1"})
    assert table.game.fight.handled and not table.game.fight.action_used
    table.command(HOST, "pick_up", {"seat": 1, "item": "g2"})
    assert table.game.fight.action_used
    with pytest.raises(Refused) as refused:
        table.command(HOST, "pick_up", {"seat": 1, "item": "g3"})
    assert refused.value.reason == "Roman has handled a thing this turn already, and the action is spent."
    assert [g.id for g in table.game.ground] == ["g3"]
