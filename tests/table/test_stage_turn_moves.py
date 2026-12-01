"""The stagehand's basic moves and the foes' opportunity attacks as events (docs/action-panel.md section 2): a move
is a feature cue on the figure it marks; Hide's Stealth and Shove's save are roll beats; a walk out of a foe's reach
is cut at the foe's blow, which is told as any blow."""

import pytest

from game.rules import fight
from game.rules.grid import parse_cell
from game.state.model import Fight
from game.table.refusal import Refused
from tests.rules.boards import Dice
from tests.table.real_world import kinds_of, real_stage


def fighting(rng=None, heroes=None):
    stage = real_stage(rng, heroes or {"roman": "L23", "nina": "B2"})
    stage.game.fight = Fight(order=["roman", "nina", "nib", "gorp"])
    fight.begin_turn(stage.game)
    stage.game.difficulty = "standard"
    return stage


def test_dodge_is_a_feature_cue_whose_state_shows_the_mark():
    stage = fighting()
    result = stage.move("roman", "dodge", "roman")
    (cue,) = stage.take()
    assert cue["cue"] == "feature" and cue["who"] == cue["by"] == "roman" and cue["feature"] == "dodge"
    assert cue["name"] == "Dodge" and cue["text"] == result["fact"]
    roman = next(f for f in cue["state"]["figures"] if f["id"] == "roman")
    assert roman["marks"] == ["dodging"] and cue["state"]["fight"]["action_used"] is True


def test_help_marks_the_foe():
    stage = fighting()
    stage.move("roman", "help", "nib")
    (cue,) = stage.take()
    nib = next(f for f in cue["state"]["figures"] if f["id"] == "nib")
    assert cue["who"] == "nib" and cue["by"] == "roman" and nib["marks"] == ["helped"]


def test_a_refused_move_raises_and_records_nothing():
    stage = fighting()
    with pytest.raises(Refused, match="A foe can see Roman: nowhere to hide."):
        stage.move("roman", "hide", "roman")
    assert stage.take() == [] and stage.game.fight.action_used is False


def test_a_hide_is_a_stealth_roll_then_the_mark():
    stage = fighting(Dice(18), {"roman": "B2", "nina": "J23"})
    stage.move("roman", "hide", "roman")
    events = stage.take()
    assert kinds_of(events) == ["roll", "feature"]
    assert events[0]["what"] == "check" and events[0]["against"] == "DC 15" and events[0]["ok"] is True


def test_a_failed_hide_is_its_roll_and_the_action_used():
    stage = fighting(Dice(2), {"roman": "B2", "nina": "J23"})
    stage.move("roman", "hide", "roman")
    assert kinds_of(stage.take()) == ["roll", "action_used"]


def test_a_shove_is_the_save_the_shove_and_the_push():
    stage = fighting(Dice(2))
    stage.move("roman", "shove", "nib")
    events = stage.take()
    assert kinds_of(events) == ["roll", "attack", "walk"]
    roll, shove, push = events
    assert roll["what"] == "save" and roll["who"] == "nib" and roll["ability"] == "dex" and roll["dc"] == 9
    assert shove["use"] == "unarmed" and push["pushed"] is True and push["who"] == "nib"
    nib_then = next(f for f in shove["state"]["figures"] if f["id"] == "nib")
    assert nib_then["cell"] == list(parse_cell("K23"))  # the shove's board: Nib not yet pushed


def test_a_walk_away_is_cut_at_the_foes_free_swing():
    stage = fighting(Dice(19, 2))
    stage.game.figures["gorp"].cell = parse_cell("Z5")
    stage.game.figures["roman"].hp = 30
    struck = stage.walk("roman", parse_cell("L19"), dash=True)
    events = stage.take()
    assert [r["by"] for r in struck] == ["nib"]
    assert kinds_of(events) == ["walk", "roll", "attack", "hit", "walk"]
    first, roll = events[0], events[1]
    assert roll["who"] == "nib" and roll["target"] == "roman"
    assert first["path"][0] == list(parse_cell("L23")) and events[-1]["path"][-1] == list(parse_cell("L19"))


def test_a_hero_who_drops_on_the_free_swing_stops_there():
    stage = fighting(Dice(19, 2))
    stage.game.figures["gorp"].cell = parse_cell("Z5")
    stage.game.figures["roman"].hp = 1
    stage.walk("roman", parse_cell("L19"), dash=True)
    events = stage.take()
    assert kinds_of(events)[-1] == "down" and stage.game.figures["roman"].cell != parse_cell("L19")
