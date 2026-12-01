"""The Sneak toggle (docs/sight-and-sneak.md section 2): POST /api/sneak {seat, on} sets the seat's hero's
`sneaking`, outside a fight only; the snapshot shows it on every hero; a sneaking hero's walk cue carries
"sneak": true; turning it off where a foe would notice the hero is noticed at once, as after a walk."""

import pytest

from game.state.model import Fight
from game.table.errors import Refused
from tests.table.real_world import real_game, real_stage
from tests.table.tables import HOST, close, make_table

P2 = type(HOST)("p2", "")
FAR = {"roman": "T22", "nina": "J18"}  # out of the pie thieves' sight


@pytest.fixture
def table(tmp_path):
    made = make_table(tmp_path)
    made.game = real_game(dict(FAR))
    made.subscribe(HOST)
    made.subscribe(P2)
    yield made
    close(made)


def shown(table, fid: str) -> dict:
    return next(f for f in table.state(HOST)["figures"] if f["id"] == fid)


def test_sneak_on_and_off_for_the_seats_hero_with_no_dm_call(table):
    reply = table.command(HOST, "sneak", {"seat": 1, "on": True})
    assert reply["v"] == table.game.v
    assert table.game.figures["roman"].sneaking is True and not table.director.busy()
    assert shown(table, "roman")["sneaking"] is True and shown(table, "nina")["sneaking"] is False
    assert "sneaking" not in shown(table, "folio")
    table.command(HOST, "sneak", {"seat": 1, "on": False})
    assert table.game.figures["roman"].sneaking is False


def test_sneak_is_for_your_own_seat_and_says_on_or_off(table):
    with pytest.raises(Refused) as refused:
        table.command(P2, "sneak", {"seat": 1, "on": True})
    assert refused.value.status == 403
    with pytest.raises(Refused, match="on or off") as refused:
        table.command(HOST, "sneak", {"seat": 1, "on": "yes"})
    assert refused.value.status == 400


def test_a_fight_is_no_time_to_sneak(table):
    table.game.fight = Fight(order=["roman", "nina", "nib", "gorp"])
    with pytest.raises(Refused, match="Not in a fight: a fight is no time to sneak.") as refused:
        table.command(HOST, "sneak", {"seat": 1, "on": True})
    assert refused.value.status == 409


def test_turning_sneak_off_in_front_of_a_foe_is_noticed_at_once(table):
    """Three squares up the lane from Nib: past the near half of his sight while sneaking, inside it once not."""
    table.game.figures["roman"].cell = (10, 19)
    table.game.figures["roman"].sneaking = True
    table.command(HOST, "sneak", {"seat": 1, "on": False})
    assert table.idle(10)
    assert "pie-thieves" in table.game.noticed and table.game.fight is not None


def test_a_sneaking_heros_walk_cue_says_so():
    stage = real_stage(heroes=dict(FAR))
    stage.game.figures["roman"].sneaking = True
    stage.walk("roman", (20, 18))
    cue = next(e for e in stage.take() if e.get("cue") == "walk")
    moves = cue.get("moves") or [cue]
    assert next(m for m in moves if m["who"] == "roman")["sneak"] is True
    assert all("sneak" not in m for m in moves if m["who"] != "roman")


def test_a_hero_walking_normally_has_no_sneak_on_its_walk():
    stage = real_stage(heroes=dict(FAR))
    stage.walk("roman", (20, 18))
    cue = next(e for e in stage.take() if e.get("cue") == "walk")
    assert all("sneak" not in m for m in cue.get("moves") or [cue])
