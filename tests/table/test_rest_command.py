"""Rests at the table (docs/heroes.md sections 3 to 5): POST /api/rest {kind} by any seated player and POST
/api/hit_die {seat} during a short rest, with no DM call; the next thing anyone does ends the rest. The rules of a
rest (game/rules/rest.py) by the SRD 5.2.1."""

import pytest

from game.rules import features, rest
from game.state.model import Fight
from game.table.errors import Refused
from tests.rules.boards import Dice
from tests.table.real_world import real_content, real_game
from tests.table.tables import GUEST, HOST, close, make_table

P2 = type(HOST)("p2", "")


@pytest.fixture
def table(tmp_path):
    made = make_table(tmp_path)
    made.game = real_game({"dottie-ironmuffin": "T22", "nina": "J23"})
    made.game.figures["nib"].cell = (40, 30)
    made.game.figures["gorp"].cell = (42, 30)
    made.subscribe(HOST)
    made.subscribe(P2)
    yield made
    close(made)


def beats_of(table, what: str) -> list[dict]:
    return [b for b in table.beats.log() if b.get("cue") == what or b.get("what") == what]


def test_a_long_rest_in_the_village_gives_every_hit_point_back_with_a_heal_cue_each(table):
    table.game.figures["dottie-ironmuffin"].hp = 3
    table.game.figures["nina"].hp = 1
    table.command(P2, "rest", {"kind": "long"})
    assert table.game.rest == "long" and not table.director.busy()
    assert [f.hp for f in table.game.heroes()] == [f.max_hp for f in table.game.heroes()]
    state, *heals = beats_of(table, "rest") + beats_of(table, "heal")
    assert state["rest"] == "long" and state["state"]["rest"] == "long"
    assert [(h["who"], h["amount"]) for h in heals] == [("dottie-ironmuffin", 10), ("nina", 8)]
    first = next(f for f in heals[0]["state"]["figures"] if f["id"] == "nina")
    assert first["hp"] == 1  # each heal cue shows only its own hero healed


def test_a_short_rest_lets_a_hero_spend_a_hit_die(table):
    dottie = table.game.figures["dottie-ironmuffin"]
    dottie.hp = 3
    table.rng = Dice(4)
    table.command(HOST, "rest", {"kind": "short"})
    table.command(HOST, "hit_die", {"seat": 1})
    assert table.game.figures["dottie-ironmuffin"].hp == 3 + 4 + 2
    roll = next(b for b in table.beats.log() if b["kind"] == "roll")
    assert roll["label"] == "Dottie Ironmuffin spends a Hit Die" and roll["heal"] == 6
    with pytest.raises(Refused, match="no Hit Dice left"):
        table.command(HOST, "hit_die", {"seat": 1})


def test_hit_dice_only_during_a_short_rest(table):
    with pytest.raises(Refused, match="during a short rest"):
        table.command(HOST, "hit_die", {"seat": 1})


def test_the_next_walk_ends_the_rest(table):
    table.command(HOST, "rest", {"kind": "short"})
    table.command(HOST, "walk", {"seat": 1, "cell": [20, 22]})
    assert table.game.rest is None
    assert beats_of(table, "rest")[-1]["rest"] is None


def test_no_rest_in_a_fight_nor_for_a_watcher(table):
    with pytest.raises(Refused) as refused:
        table.command(GUEST, "rest", {"kind": "short"})
    assert refused.value.status == 403
    table.game.fight = Fight(order=["dottie-ironmuffin", "nina"], move_left=6)
    with pytest.raises(Refused, match="Not in a fight"):
        table.command(HOST, "rest", {"kind": "short"})


# --- the rules --------------------------------------------------------------------------------------------------


def test_no_long_rest_where_the_zone_has_no_place_for_one():
    game = real_game({"roman": "B2", "nina": "C2"}, zone="underburrow")
    assert "no safe place for a long rest" in rest.refusal(game, real_content(), "long")
    assert rest.refusal(game, real_content(), "short") is None


def test_no_rest_while_a_foe_that_noticed_the_party_is_about():
    game = real_game()
    game.noticed = ["pie-thieves"]
    assert "A foe has seen the party" in rest.refusal(game, real_content(), "short")


def test_a_short_rest_gives_back_one_second_wind_and_a_long_rest_all():
    game, content = real_game({"dottie-ironmuffin": "T22", "nina": "J23"}), real_content()
    sheet = features.own(game, content, "dottie-ironmuffin")
    features.spend(sheet, "second-wind", 2)
    rest.begin(game, content, "short")
    assert features.left(content, sheet, "second-wind") == 1
    game.figures["nina"].inspired = 6
    features.spend(sheet, "second-wind")
    sheet["spent"]["hit_dice"] = 1
    game.figures["dottie-ironmuffin"].used = {"x": 1}
    rest.begin(game, content, "long")
    assert features.left(content, sheet, "second-wind") == 2 and sheet["spent"]["hit_dice"] == 0
    assert game.figures["nina"].inspired == 0 and game.figures["dottie-ironmuffin"].used == {}
