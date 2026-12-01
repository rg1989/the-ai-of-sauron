"""The stagehand's gear (docs/heroes.md sections 3 and 4): equip, stow and drop, each a cue whose state shows the
change (the hands, the pack, the AC, the attacks and the sheet); a weapon drawn at the attack is an equip cue before
the roll; a thrown weapon is the thrower's drop onto the target's square. A change through give or pick up puts
the numbers right too."""

import random

import pytest

from game.state.model import Held
from game.table.refusal import Refused
from tests.table.real_world import kinds_of, real_stage


def hero_in(event: dict, hero: str) -> dict:
    return next(f for f in event["state"]["figures"] if f["id"] == hero)


def test_equip_is_a_cue_with_the_new_hands_in_its_state():
    stage = real_stage()
    stage.gear("roman", "equip", "dagger", "left")
    [event] = stage.take()
    assert event["cue"] == "equip" and event["who"] == "roman" and event["text"] == "Roman draws the dagger."
    roman = hero_in(event, "roman")
    assert roman["holds"]["left"]["item"] == "dagger" and [i["item"] for i in roman["pack"]] == ["dagger"]
    staff = next(a for a in roman["sheet"]["attacks"] if a["id"] == "quarterstaff")
    assert staff["damage"] == "1d6-1"


def test_stow_and_the_ac_follow_in_the_state():
    stage = real_stage()
    stage.gear("nina", "stow", "body")
    [event] = stage.take()
    nina = hero_in(event, "nina")
    assert nina["ac"] == 12 and [i["item"] for i in nina["pack"]] == ["dagger", "leather-armor"]
    assert event["text"] == "Nina takes off the leather armor."


def test_gear_drop_from_a_slot_or_the_pack_lies_on_the_square():
    stage = real_stage(heroes={"roman": "L23", "nina": "L24"})
    stage.gear("roman", "drop", "dagger")
    stage.gear("roman", "drop", "dagger")  # the kit's two
    event = stage.take()[-1]
    assert event["cue"] == "drop" and [g["item"] for g in event["state"]["ground"]] == ["dagger", "dagger"]
    assert "dagger" not in [a["id"] for a in hero_in(event, "roman")["attacks"]]


def test_a_refused_change_says_why_and_changes_nothing():
    stage = real_stage()
    with pytest.raises(Refused, match="Roman has no shield in the pack."):
        stage.gear("roman", "equip", "shield")
    with pytest.raises(Refused, match="equip, stow or drop"):
        stage.gear("roman", "wave", "dagger")
    assert stage.take() == []


def test_a_weapon_drawn_at_the_attack_is_an_equip_cue_before_the_roll():
    stage = real_stage(rng=random.Random(3), heroes={"roman": "K20", "nina": "J23"})
    stage.attack("roman", "nib", "dagger-thrown")
    events = stage.take()
    kinds = kinds_of(events)
    assert kinds.index("equip") < kinds.index("roll") < kinds.index("attack")
    thrown = next(e for e in events if e.get("cue") == "drop" and e.get("thrown"))
    assert thrown["who"] == "roman"
    lying = next(g for g in thrown["state"]["ground"] if g["id"] == thrown["item"])
    assert lying["item"] == "dagger" and lying["cell"] == list(stage.game.figures["nib"].cell)


def test_a_pie_picked_up_into_the_free_hand_makes_the_staff_one_handed():
    stage = real_stage()
    stage.give("pie", "nib", "roman")
    roman = stage.game.figures["roman"]
    assert roman.holds["left"] == Held("pie")
    assert next(a for a in roman.attacks if a.id == "quarterstaff").damage == "1d6-1"
