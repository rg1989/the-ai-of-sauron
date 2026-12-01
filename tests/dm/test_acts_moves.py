"""The acts that move figures: walk, flee, travel, join and leave the party, emote, end_turn (contracts section 5,
docs/integration.md section 5). Real content: Roman and Nina beside Nib and Gorp in Well Lane."""

import pytest

from game.dm import acts
from game.dm.acts.base import Ctx
from game.table.refusal import Refused
from tests.rules.boards import Dice
from tests.table.real_world import real_stage


def do(stage, act: str, fields: dict, hero: str | None = "roman") -> Ctx:
    ctx = Ctx(hero=hero)
    acts.apply(stage, act, fields, ctx)
    return ctx


def test_the_dm_walks_a_person_to_a_named_place():
    stage = real_stage()
    do(stage, "walk", {"who": "gorp", "to": "the old well"})
    gorp = stage.game.figures["gorp"]
    assert max(abs(gorp.cell[0] - 9), abs(gorp.cell[1] - 25)) <= 2


def test_a_walk_to_a_figure_or_a_cell():
    stage = real_stage()
    do(stage, "walk", {"who": "roman", "to": "folio"})
    do(stage, "walk", {"who": "nina", "to": "F24"}, hero="nina")
    assert stage.game.figures["nina"].cell == (5, 23)


def test_a_hero_walks_only_when_their_player_asked():
    stage = real_stage()
    with pytest.raises(Refused, match="Nina walks only when her player says so|only when their player"):
        do(stage, "walk", {"who": "nina", "to": "F24"})


def test_a_posted_figure_stays_at_its_post():
    stage = real_stage()
    with pytest.raises(Refused, match="posted"):
        do(stage, "walk", {"who": "maple", "to": "Well Lane"})


def test_an_unknown_place_is_refused_with_what_to_use():
    stage = real_stage()
    with pytest.raises(Refused, match="no place called the moon"):
        do(stage, "walk", {"who": "gorp", "to": "the moon"})


def test_in_a_fight_a_creature_moves_only_on_its_own_turn():
    stage = real_stage(Dice(20, 1, 1, 1))
    stage.start_fight(["nib", "gorp"])
    with pytest.raises(Refused, match="own turn"):
        do(stage, "walk", {"who": "gorp", "to": "F24"})


def test_nib_flees_down_the_well():
    stage = real_stage()
    do(stage, "flee", {"who": "nib"})
    assert stage.game.figures["nib"].zone == "underburrow"


def test_a_hero_does_not_flee():
    with pytest.raises(Refused):
        do(real_stage(), "flee", {"who": "roman"})


def test_travel_by_the_exits_name_takes_the_party_and_ends_the_steps():
    stage = real_stage(heroes={"roman": "J24", "nina": "I24"})
    ctx = do(stage, "travel", {"exit": "the old well"})
    assert ctx.travelled and ctx.stop
    assert stage.game.zone == "underburrow"


def test_travel_needs_a_hero_at_the_exit():
    stage = real_stage(heroes={"roman": "J12", "nina": "K12"})
    with pytest.raises(Refused, match="walk there first"):
        do(stage, "travel", {"exit": "J26"})


def test_an_unknown_exit_is_refused():
    with pytest.raises(Refused, match="no way out called"):
        do(real_stage(), "travel", {"exit": "the chimney"})


def test_join_party_takes_a_follower_but_not_a_posted_one():
    stage = real_stage()
    do(stage, "join_party", {"who": "gorp"})
    assert stage.game.figures["gorp"].follows == "party"
    do(stage, "leave_party", {"who": "gorp"})
    assert stage.game.figures["gorp"].follows is None
    with pytest.raises(Refused, match="posted"):
        do(stage, "join_party", {"who": "maple"})


def test_an_emote_by_a_figure_here():
    stage = real_stage()
    do(stage, "emote", {"who": "nib", "emote": "laugh"})
    assert stage.take()[0]["emote"] == "laugh"


def test_end_turn_only_for_the_current_hero_in_a_fight():
    stage = real_stage(Dice(20, 1, 1, 1))
    with pytest.raises(Refused, match="no fight"):
        do(stage, "end_turn", {})
    stage.start_fight(["nib", "gorp"])
    ctx = do(stage, "end_turn", {})
    assert ctx.end_turn and ctx.stop
    with pytest.raises(Refused, match="not Nina's turn"):
        do(stage, "end_turn", {}, hero="nina")
