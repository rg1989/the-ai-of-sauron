"""My hero's gear from the inventory (POST /api/gear {seat, do, item, slot?}): equip, stow and drop, with no DM
call; only the hero's own player; in a fight only on the hero's turn, with the book's price (docs/heroes.md 3)."""

import pytest

from game.state.model import Fight, Held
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


def test_equip_draws_the_dagger_with_no_dm_call(table):
    table.command(HOST, "gear", {"seat": 1, "do": "equip", "item": "dagger", "slot": "left"})
    roman = table.game.figures["roman"]
    assert roman.holds["left"] == Held("dagger") and roman.pack == [Held("dagger")]
    assert not table.director.busy() and table.floor.view()["open"]
    cue = next(b for b in table.beats.log() if b.get("cue") == "equip")
    assert cue["who"] == "roman" and cue["text"] == "Roman draws the dagger."


def test_another_players_hero_is_not_mine(table):
    with pytest.raises(Refused) as refused:
        table.command(P2, "gear", {"seat": 1, "do": "stow", "item": "right"})
    assert refused.value.status == 403


def test_stow_and_drop(table):
    table.command(HOST, "gear", {"seat": 1, "do": "stow", "slot": "right", "item": ""})
    assert [h.item for h in table.game.figures["roman"].pack] == ["dagger", "dagger", "quarterstaff"]
    table.command(HOST, "gear", {"seat": 1, "do": "drop", "item": "quarterstaff"})
    assert [g.item for g in table.game.ground] == ["quarterstaff"]


def test_in_a_fight_only_on_my_turn_and_armour_is_refused(table):
    table.game.fight = Fight(order=["nina", "roman"], move_left=7)
    with pytest.raises(Refused, match="It is Nina's turn."):
        table.command(HOST, "gear", {"seat": 1, "do": "stow", "item": "right"})
    table.game.fight = Fight(order=["nina", "roman"], move_left=7)
    with pytest.raises(Refused, match="Armour takes minutes"):
        table.command(P2, "gear", {"seat": 2, "do": "stow", "item": "body"})
