"""The stagehand's class features and roll notes (docs/heroes.md sections 2 and 4): a feature used from the turn bar
is its heal or feature cue (no attack cue, no fight opened); what a feature added to a blow is in the roll's notes."""

from game.state.model import Fight
from tests.rules.boards import Dice
from tests.table.real_world import kinds_of, real_stage

PARTY = {"dottie-ironmuffin": "L23", "nina": "J23"}


def test_second_wind_outside_a_fight_is_a_roll_and_a_heal_cue_and_opens_no_fight():
    stage = real_stage(Dice(4), PARTY)
    stage.game.figures["dottie-ironmuffin"].hp = 2
    stage.attack("dottie-ironmuffin", "dottie-ironmuffin", "second-wind")
    events = stage.take()
    assert kinds_of(events) == ["roll", "heal"] and stage.game.fight is None
    roll, heal = events
    assert roll["label"] == "Dottie Ironmuffin's Second Wind heals Dottie Ironmuffin" and roll["total"] == 5
    assert heal["who"] == heal["by"] == "dottie-ironmuffin" and heal["amount"] == 5


def test_bardic_inspiration_is_a_feature_cue_on_the_friend():
    stage = real_stage(heroes={"nina": "J23", "dottie-ironmuffin": "L23"})
    stage.game.fight = Fight(order=["nina", "dottie-ironmuffin", "nib", "gorp"], move_left=7)
    stage.attack("nina", "dottie-ironmuffin", "bardic-inspiration")
    (cue,) = stage.take()
    assert cue["cue"] == "feature" and cue["who"] == "dottie-ironmuffin" and cue["by"] == "nina"
    assert cue["feature"] == "bardic-inspiration" and cue["name"] == "Bardic Inspiration"
    shown = next(f for f in cue["state"]["figures"] if f["id"] == "dottie-ironmuffin")
    assert shown["inspired"] == 6 and cue["state"]["fight"]["bonus_used"] is True


def test_what_a_feature_added_to_a_blow_is_in_the_roll_notes():
    stage = real_stage(Dice(10, 5, 5, 5, 15, 1, 1, 2, 2), {"dottie-ironmuffin": "L23", "nina": "B2"})
    stage.game.figures["nib"].hp = 30
    stage.attack("dottie-ironmuffin", "nib", "greatsword")
    roll = next(e for e in stage.take() if e["kind"] == "roll")
    assert roll["notes"] == ["Savage Attacker: rolled 5 and 7, kept the higher"] and roll["damage"] == 7
