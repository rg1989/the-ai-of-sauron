"""A locked door can be opened (package G1, rule 2), on the real Thimblewick with the night watchman's door (AH13,
lock 12) given a story lock in the test: `{"key": "pie"}`, kept by the Mayor. A hero who carries the key walks
through it and it opens for good (the key stays with the hero); the DM's `unlock` opens it when its keeper stands
within three squares of the door or of a hero, or a hero carries its key, and is refused with the reason otherwise.
Today's doors (a DC lock and nothing else) stay shut: a walk is refused by the door's name, `unlock` by "nothing
opens it". The state keeps the unlocked doors; a quest may be done when one is unlocked."""

import copy
from dataclasses import asdict, replace

import pytest

from game.dm.acts import apply
from game.dm.acts.base import Ctx
from game.rules import quests
from game.rules.board import locked_cells
from game.rules.grid import parse_cell
from game.state.model import Held
from game.state.store import game_from
from game.table.refusal import Refused
from game.table.stagehand import Stagehand
from tests.table.real_world import kinds_of, real_content, real_game

WATCH = "the night watchman's door"
DOOR, INSIDE, OUTSIDE = "AH13", "AH12", "AH14"
QUEST = {"id": "watch", "name": "The watch", "summary": "Get in.", "giver": None, "hidden": False}


def door_content(key: str | None = "pie", kept_by=("mayor",), opens: bool = True, quest=None):
    content = real_content()
    zone = content.zones["thimblewick"]
    doors = tuple(
        replace(d, opens=opens, key=key, kept_by=tuple(kept_by)) if d.name == WATCH else d for d in zone.doors
    )
    act = content.act if quest is None else replace(content.act, quests=(*content.act.quests, quest))
    return replace(content, zones={**content.zones, "thimblewick": replace(zone, doors=doors)}, act=act)


def stage(content=None, mayor: str | None = None) -> Stagehand:
    game = real_game({"roman": OUTSIDE, "nina": "AF14"})
    if mayor:
        game.figures["mayor"].cell = parse_cell(mayor)
    return Stagehand(game, content or door_content())


def unlock(s: Stagehand, door: str = DOOR) -> None:
    apply(s, "unlock", {"door": door}, Ctx(hero="roman", said="Please open the door."))


def refused(s: Stagehand, words: str, door: str = DOOR) -> None:
    before = copy.deepcopy(s.game)
    with pytest.raises(Refused, match=words):
        unlock(s, door)
    assert s.game == before and s.events == []


def test_today_s_locked_door_stays_shut():
    s = stage(real_content(), mayor="AI14")
    with pytest.raises(Refused, match="The night watchman's door is locked."):
        s.walk("roman", INSIDE)
    refused(s, "Nothing in this story opens the night watchman's door: it stays shut.")
    refused(stage(), "Nothing in this story opens the door of Number 3, Lower Lane: it stays shut.", "E38")


def test_a_hero_without_the_key_cannot_walk_through():
    with pytest.raises(Refused, match="The night watchman's door is locked."):
        stage().walk("roman", INSIDE)


def test_a_hero_who_carries_the_key_walks_through_and_it_opens_for_good():
    s = stage()
    s.game.figures["roman"].pack.append(Held("pie"))
    s.walk("roman", INSIDE)
    assert s.game.figures["roman"].cell == parse_cell(INSIDE)
    assert s.game.doors_unlocked == ["thimblewick:AH13"] and parse_cell(DOOR) in s.game.doors_open
    assert Held("pie") in s.game.figures["roman"].pack  # the key stays with the hero
    events = s.take()
    assert kinds_of(events)[-1] == "unlock" and events[-1]["door"] == WATCH
    assert parse_cell(DOOR) not in locked_cells(s.game, s.content.zones["thimblewick"])  # for everyone now


def test_unlock_is_refused_when_the_keeper_is_far_and_nobody_carries_the_key():
    refused(stage(), "Nobody here can open the night watchman's door: Mayor .* keeps it")


def test_unlock_opens_the_door_when_its_keeper_stands_near_it():
    s = stage(mayor="AJ14")
    unlock(s)
    assert s.game.doors_unlocked == ["thimblewick:AH13"] and parse_cell(DOOR) in s.game.doors_open
    assert kinds_of(s.take()) == ["unlock"]
    s.walk("nina", INSIDE)  # anyone walks through now


def test_unlock_opens_the_door_when_its_keeper_stands_near_a_hero():
    s = stage(mayor="AC14")  # three squares from Nina at AF14, five from the door
    unlock(s)
    assert s.game.doors_unlocked == ["thimblewick:AH13"]


def test_unlock_opens_the_door_when_a_hero_carries_its_key():
    s = stage()
    s.game.figures["nina"].holds["left"] = Held("pie")
    unlock(s, WATCH)  # by its name too
    assert s.game.doors_unlocked == ["thimblewick:AH13"]


def test_a_door_unlocked_already_or_no_door_is_refused():
    s = stage(mayor="AJ14")
    unlock(s)
    s.take()
    refused(s, "The night watchman's door stands open already")
    refused(s, "There is no door 'the moon door' here", "the moon door")
    refused(s, "The door of Butterbun Hall is not locked", "U11")


def test_a_story_lock_with_no_key_opens_only_by_its_keeper():
    s = stage(door_content(key=None), mayor="AJ14")
    unlock(s)
    assert s.game.doors_unlocked == ["thimblewick:AH13"]


def test_a_quest_is_done_when_its_door_is_unlocked():
    content = door_content(quest={**QUEST, "done": {"unlocked": DOOR}})
    s = stage(content, mayor="AJ14")
    s.game.quests["watch"] = "open"
    assert quests.finish(s.game, content) == []
    unlock(s)
    assert quests.finish(s.game, content) == ["watch"]


def test_the_unlocked_doors_are_saved():
    s = stage(mayor="AJ14")
    unlock(s)
    assert game_from(asdict(s.game)).doors_unlocked == ["thimblewick:AH13"]


def test_the_snapshot_shows_the_door_unlocked():
    s = stage(mayor="AJ14")
    unlock(s)
    shown = s.take()[-1]["state"]["map"]
    assert shown["doors_unlocked"] == [DOOR] and DOOR in shown["doors_open"]


def test_a_door_named_as_the_prompt_lists_it_is_found():
    s = stage(mayor="AJ14")
    unlock(s, "the night watchman's door (AH13)")  # the LOCKED DOORS line's own words (a playtest)
    assert s.game.doors_unlocked == ["thimblewick:AH13"]
