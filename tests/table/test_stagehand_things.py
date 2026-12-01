"""The stagehand's things and creatures: give, drop, pick up, spawn, catch, flee, join and leave the party.
Real content: Roman (staff in his right hand) and Nina (dagger) beside Nib (two pies) and Gorp (a pie)."""

import pytest

from game.state.model import Held
from game.table.refusal import Refused
from tests.table.real_world import ids_in, kinds_of, real_stage


def test_nib_gives_a_pie_to_roman_who_takes_it_in_his_free_hand():
    stage = real_stage()
    stage.give("pie", "nib", "roman")
    [event] = stage.take()
    assert event == {**event, "kind": "cue", "cue": "give", "who": "nib", "to": "roman", "item": "pie"}
    roman = stage.game.figures["roman"]
    assert roman.holds["left"] == Held("pie") and list(stage.game.figures["nib"].holds) == ["left"]


def test_a_hero_with_full_hands_puts_a_gift_in_the_pack():
    stage = real_stage()
    stage.give("pie", "nib", "roman")
    stage.give("pie", "nib", "roman")
    assert stage.game.figures["roman"].pack == [Held("dagger"), Held("dagger"), Held("pie")]  # his 2 daggers first


def test_a_giver_must_have_the_thing_and_stand_near():
    stage = real_stage()
    with pytest.raises(Refused, match="Gorp has no sunglasses to give."):
        stage.give("sunglasses", "gorp", "roman")
    with pytest.raises(Refused, match="too far"):
        stage.give("pie", "gorp", "nina")
    assert stage.take() == []


def test_maple_hands_out_a_pie_from_her_stock():
    stage = real_stage(heroes={"roman": "X23", "nina": "W23"})
    stage.give("gooseberry-pie", "maple", "roman")
    assert stage.game.figures["roman"].holds["left"] == Held("gooseberry-pie")


def test_a_drop_by_item_lies_on_the_square_and_can_be_picked_up_again():
    stage = real_stage(heroes={"roman": "L23", "nina": "L24"})
    stage.drop("roman", "quarterstaff")
    stage.pick_up("nina", "g1")
    drop, pick = stage.take()
    assert drop["cue"] == "drop" and drop["item"] == "g1" and drop["state"]["ground"][0]["cell"] == [11, 22]
    assert pick["cue"] == "pick_up" and pick["state"]["ground"] == []
    assert stage.game.figures["nina"].holds["left"] == Held("quarterstaff")


def test_a_ground_item_too_far_is_not_picked_up():
    stage = real_stage()
    stage.drop("gorp", "pie")
    with pytest.raises(Refused, match="too far"):
        stage.pick_up("nina", "g1")


def test_a_spawned_kobold_stands_beside_the_one_it_was_spawned_near():
    stage = real_stage()
    fid = stage.spawn("kobold", "Scratch", "roman", "neutral", "shiny-button")
    [event] = stage.take()
    assert fid == "scratch" and event["cue"] == "spawn" and event["who"] == "scratch"
    assert "scratch" in ids_in(event)
    scratch = stage.game.figures["scratch"]
    assert scratch.model == "creatures/kobold" and scratch.holds == {"right": Held("shiny-button")}
    assert max(abs(scratch.cell[0] - 11), abs(scratch.cell[1] - 22)) <= 2


def test_a_spawn_needs_a_spawnable_kind_and_a_new_name():
    stage = real_stage()
    with pytest.raises(Refused, match="not a kind you may spawn: use kobold"):
        stage.spawn("mimic", "Lid", "roman", "foe")
    with pytest.raises(Refused, match="The name gorp is taken"):
        stage.spawn("kobold", "gorp", "roman", "foe")
    with pytest.raises(Refused, match="The name Roman is taken"):
        stage.spawn("kobold", "Roman", "nina", "foe")


def test_no_more_than_three_newcomers_stand_at_once():
    stage = real_stage()
    for name in ("Scratch", "Itch", "Twitch"):
        stage.spawn("kobold", name, "roman", "neutral")
    with pytest.raises(Refused, match="newcomers"):
        stage.spawn("kobold", "Snitch", "roman", "neutral")


def test_a_befriended_gorp_drops_his_pie_bursts_and_his_page_goes_home_once():
    stage = real_stage()
    stage.catch("gorp", "befriend")
    stage.catch("nib", "trick")
    events = stage.take()
    assert kinds_of(events) == ["drop", "burst", "drop", "drop", "burst"]
    assert events[0]["who"] == "gorp" and events[1]["how"] == "befriend"
    assert "gorp" not in ids_in(events[1])
    assert stage.game.pages == ["kobold"]


def test_a_hero_or_a_person_cannot_be_caught():
    stage = real_stage()
    with pytest.raises(Refused, match="cannot be caught"):
        stage.catch("folio", "befriend")


def test_nib_flees_down_the_old_well_and_stands_in_the_underburrow():
    stage = real_stage()
    stage.flee("nib")
    [event] = stage.take()
    assert event["cue"] == "flee" and event["exit"] == [9, 25] and event["path"][-1] == [9, 23]
    assert "nib" not in ids_in(event)
    assert stage.game.figures["nib"].zone == "underburrow"


def test_only_a_creature_with_a_flee_rule_flees():
    stage = real_stage()
    with pytest.raises(Refused, match="nowhere to flee"):
        stage.flee("folio")


def test_a_spawned_guide_joins_the_party_and_leaves_it():
    stage = real_stage()
    stage.spawn("kobold", "Scratch", "roman", "neutral")
    stage.join_party("scratch")
    assert stage.game.figures["scratch"].follows == "party" and stage.game.figures["scratch"].side == "friend"
    stage.leave_party("scratch")
    assert stage.game.figures["scratch"].follows is None
    events = stage.take()
    assert kinds_of(events) == ["spawn", "join_party", "leave_party"]
    assert [e["kind"] for e in events[1:]] == ["cue", "cue"]  # the board shows both (a nod, a wave)
    assert events[1]["side"] == "friend" and events[1]["who"] == "scratch"


def test_a_spawned_figure_walks_in_from_the_nearest_door_exit_or_edge():
    stage = real_stage()
    stage.spawn("kobold", "Scratch", "roman", "neutral")
    [event] = stage.take()
    path = [tuple(c) for c in event["path"]]
    scratch = stage.game.figures["scratch"]
    zone = stage.content.zones["thimblewick"]
    from game.rules.walk_in import entrances

    assert path[-1] == scratch.cell and len(path) > 1
    assert path[0] in entrances(zone)
    assert all(max(abs(a[0] - b[0]), abs(a[1] - b[1])) == 1 for a, b in zip(path, path[1:], strict=False))
