"""The rules every act keeps (review findings): who may ask for it, whose turn it is, and what a name means.

Real content: Roman (L23) and Nina (J23) beside Nib (K23) and Gorp (M24) in Well Lane.
"""

import pytest

from game.dm import acts
from game.dm.acts.base import Act, Ctx, Field
from game.state.model import Fight
from game.table.refusal import Refused
from tests.rules.boards import Dice
from tests.table.real_world import real_stage


def do(stage, act: str, fields: dict, hero: str | None = "roman") -> Ctx:
    ctx = Ctx(hero=hero)
    acts.apply(stage, act, fields, ctx)
    return ctx


# --- an engine ask (no player spoke) changes nothing -----------------------------------------------------------


@pytest.mark.parametrize(
    ("act", "fields"),
    [
        ("travel", {"exit": "J26"}),
        ("catch", {"who": "nib", "how": "befriend"}),
        ("give", {"item": "pie", "from": "gorp", "to": "nib"}),
        ("walk", {"who": "gorp", "to": "the old well"}),
        ("spawn", {"kind": "kobold", "name": "Zip", "near": "nib", "side": "foe"}),
    ],
)
def test_an_engine_ask_refuses_every_act_that_changes_the_story(act, fields):
    stage = real_stage(Dice(10), heroes={"roman": "J25", "nina": "K25"})
    before = repr(stage.game)
    with pytest.raises(Refused, match="only say"):
        do(stage, act, fields, hero=None)
    assert repr(stage.game) == before


def test_an_engine_ask_may_still_play_an_emote():
    stage = real_stage()
    do(stage, "emote", {"who": "nib", "emote": "laugh"}, hero=None)
    assert [e["emote"] for e in stage.take()] == ["laugh"]


def test_travel_goes_only_when_a_player_named_it():
    stage = real_stage(heroes={"roman": "J25", "nina": "K25"})
    do(stage, "travel", {"exit": "J26"})
    assert stage.game.zone == "underburrow"


# --- turns -----------------------------------------------------------------------------------------------------


def test_a_creature_flees_only_on_its_own_turn():
    stage = real_stage()
    stage.game.fight = Fight(order=["roman", "nina", "nib", "gorp"], move_left=7)
    with pytest.raises(Refused, match="own turn"):
        do(stage, "flee", {"who": "nib"})
    assert stage.game.figures["nib"].cell == (10, 22)


def test_a_dm_walk_of_the_speaking_hero_never_dashes():
    stage = real_stage()
    stage.game.fight = Fight(order=["roman", "nina", "nib", "gorp"], move_left=2)
    with pytest.raises(Refused):
        do(stage, "walk", {"who": "roman", "to": "L18"})
    battle = stage.game.fight
    assert stage.game.figures["roman"].cell == (11, 22)
    assert not battle.action_used and battle.move_left == 2


def test_a_ground_item_goes_only_to_the_hero_whose_player_spoke():
    stage = real_stage()
    stage.drop("nib", "pie")
    ground = stage.game.ground[-1].id
    with pytest.raises(Refused, match="Nina"):
        do(stage, "give", {"item": ground, "from": "ground", "to": "nina"})
    assert any(g.id == ground for g in stage.game.ground)


# --- names -----------------------------------------------------------------------------------------------------


def test_a_place_name_that_fits_several_places_is_refused_with_the_choices():
    stage = real_stage()
    with pytest.raises(Refused, match="Well Lane") as refused:
        do(stage, "walk", {"who": "gorp", "to": "lane"})
    assert "Lower Lane" in refused.value.reason
    assert stage.game.figures["gorp"].cell == (12, 23)


def test_a_place_named_in_full_or_by_its_own_words_is_found():
    stage = real_stage()
    do(stage, "walk", {"who": "gorp", "to": "the duck pond"})
    do(stage, "walk", {"who": "nib", "to": "Pond"})


def test_a_word_that_is_only_part_of_a_word_names_no_place():
    stage = real_stage()
    with pytest.raises(Refused, match="no place called"):
        do(stage, "walk", {"who": "gorp", "to": "pon"})


def test_an_exit_named_by_a_word_of_one_exit_is_that_exit():
    stage = real_stage(heroes={"roman": "J25", "nina": "K25"})
    do(stage, "travel", {"exit": "well"})
    assert stage.game.zone == "underburrow"


def test_an_exit_name_that_is_part_of_a_word_is_refused():
    stage = real_stage(heroes={"roman": "J25", "nina": "K25"})
    with pytest.raises(Refused, match="no way out called"):
        do(stage, "travel", {"exit": "wel"})


# --- the registry ----------------------------------------------------------------------------------------------


def test_two_acts_that_give_one_field_name_two_kinds_are_an_error():
    walk = acts.ACTS["walk"]
    other = Act("hop", (Field("to", "the figure ids", kind="list"),), "hop.", walk.apply)
    with pytest.raises(ValueError, match="'to'"):
        acts.merge_fields([walk, other])


def test_the_reply_schema_takes_every_choice_and_range_from_the_registry():
    from game.dm import reply

    props = reply.REPLY_SCHEMA["properties"]["steps"]["items"]["properties"]["do"]["properties"]
    assert props["how"]["enum"] == list(acts.ACTS["catch"].fields[1].choices)
    assert props["side"]["enum"] == ["friend", "foe", "neutral"]
    dc = next(f for f in acts.ACTS["check"].fields if f.name == "dc")
    assert (props["dc"]["minimum"], props["dc"]["maximum"]) == (dc.low, dc.high)
    _, problems = reply.parse(
        {"steps": [{"do": {"act": "check", "who": "roman", "skill": "athletics", "dc": 99, "why": "climb"}}]}
    )
    assert problems == [f"step 1: check 'dc' must be from {dc.low} to {dc.high} ({dc.help})."]
