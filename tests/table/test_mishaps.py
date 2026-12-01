"""Mishaps (docs/notes/patience-design.md section 3): code lands them, in turn (cold, jinx, hurt, then cold again),
only on the hero whose player fooled around; a kind that cannot land now gives way to the next. Real content, Well
Lane: Roman and Nina beside Nib, Gorp and Folio."""

from game.rules import jinx, patience
from game.table import mishaps
from tests.table.real_world import kinds_of, real_stage


def mishap_beat(events) -> dict:
    return next(e for e in events if e["kind"] == "state" and e.get("what") == "mishap")


def test_the_kinds_come_in_turn_and_start_again_after_the_last():
    stage = real_stage()
    landed = [mishaps.land(stage, "roman") for _ in range(4)]
    assert landed == ["cold", "jinx", "hurt", "cold"]
    assert stage.game.mishaps == {"roman": 4}


def test_cold_turns_everyone_in_sight_who_is_not_a_hero_one_step_cooler():
    stage = real_stage()
    stage.game.figures["nib"].feels = 3
    assert mishaps.land(stage, "roman") == "cold"
    figures = stage.game.figures
    assert figures["nib"].feels == 2
    assert figures["gorp"].feels == 1  # no view yet counts as neutral
    assert figures["roman"].feels is None and figures["nina"].feels is None
    events = stage.take()
    assert "feels" in kinds_of(events)
    beat = mishap_beat(events)
    assert beat["hero"] == "roman" and beat["mishap"] == "cold"
    assert beat["notes"] == ["Roman's mishap: the people here think less of the party"]


def test_a_jinx_gives_the_hero_three_rolls_at_a_disadvantage():
    stage = real_stage()
    stage.game.mishaps = {"roman": 1}
    assert mishaps.land(stage, "roman") == "jinx"
    assert stage.game.jinxed == {"roman": patience.JINX_ROLLS}
    assert jinx.edge(stage.game, stage.game.figures["roman"]) == jinx.NOTE
    assert mishap_beat(stage.take())["notes"] == ["Roman's mishap: bad luck on the next 3 rolls"]


def test_a_hurt_costs_a_tenth_of_max_hp_with_a_hit_cue_and_never_downs_the_hero():
    stage = real_stage()
    stage.game.mishaps = {"roman": 2}
    roman = stage.game.figures["roman"]
    full = roman.hp
    lost = max(1, roman.max_hp // patience.HURT_SHARE)
    assert mishaps.land(stage, "roman") == "hurt"
    assert roman.hp == full - lost and not roman.down
    events = stage.take()
    hit = next(e for e in events if e.get("cue") == "hit")
    assert hit["who"] == "roman" and hit["damage"] == lost and hit["mishap"] is True
    assert mishap_beat(events)["notes"] == [f"Roman's mishap: hurt, {lost} HP lost"]
    roman.hp = 2
    stage.game.mishaps = {"roman": 2}
    mishaps.land(stage, "roman")
    assert roman.hp == 1  # never below 1


def test_a_kind_that_cannot_land_gives_way_to_the_next():
    stage = real_stage()
    stage.game.mishaps = {"roman": 2}
    stage.game.figures["roman"].hp = 1  # a hurt would down him: the cold comes instead
    assert mishaps.land(stage, "roman") == "cold"
    assert stage.game.figures["roman"].hp == 1
    assert stage.game.mishaps == {"roman": 4}  # the next is the jinx


def test_cold_with_nobody_in_sight_gives_way_to_the_jinx():
    stage = real_stage()
    for fig in stage.game.figures.values():
        if fig.side != "hero":
            fig.zone = "underburrow"
    assert mishaps.land(stage, "roman") == "jinx"


def test_only_the_fooling_heros_numbers_change():
    stage = real_stage()
    nina = stage.game.figures["nina"]
    hp = nina.hp
    for _ in range(3):
        mishaps.land(stage, "roman")
    assert nina.hp == hp and "nina" not in stage.game.jinxed and "nina" not in stage.game.mishaps
