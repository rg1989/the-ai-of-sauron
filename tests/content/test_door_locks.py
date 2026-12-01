"""How a door is written (package G1, rule 2): `"lock": <DC>` as today (shut, and nothing in play opens it),
`"lock": {"key": "<item id>"}` (a story lock: a hero who carries the key opens it, or the DM's unlock when its
keeper is near), `"lock": {"key": null}` (only its keeper's word opens it), and `"kept_by": [<person id>, ...]`.
The check: a key is an item of the catalogue, a keeper a person of the act, a story lock has a key or a keeper, and
a quest done `{"unlocked": "<door>"}` names one story-locked door of the act's built zones."""

import pytest

from game.content import check_quests
from game.content.load import ContentError, load
from tests.content.conftest import edit
from tests.content.test_check import MEADOW, change_act, one, problems


def door(tree, **entry) -> None:
    def change(zone):
        zone["rows"][2] = "#...+..#"
        zone["legend"]["+"] = "door"
        zone["doors"] = {"E3": {"name": "the shed door", **entry}}

    edit(tree[0].joinpath(*MEADOW), change)


def the_door(tree):
    return load(tree[0]).zones["meadow"].doors[0]


def test_a_dc_lock_loads_as_today(tree):
    door(tree, lock=12, kept_by=["folio"])
    found = the_door(tree)
    assert (found.lock, found.opens, found.key, found.kept_by, found.locked) == (12, False, None, ("folio",), True)
    assert problems(tree) == []


def test_a_door_with_no_lock_is_not_locked(tree):
    door(tree)
    assert the_door(tree).locked is False


def test_a_key_lock_loads_its_key_and_passes(tree):
    door(tree, lock={"key": "pie"}, kept_by=["folio"])
    found = the_door(tree)
    assert (found.lock, found.opens, found.key, found.locked) == (0, True, "pie", True)
    assert problems(tree) == []


def test_a_lock_of_another_shape_cannot_load(tree):
    door(tree, lock="iron")
    with pytest.raises(ContentError, match="lock is a DC or"):
        load(tree[0])


def test_a_key_must_be_an_item(tree):
    door(tree, lock={"key": "moon"})
    one(tree, "the shed door", "key moon is no item of the catalogue")


def test_a_keeper_must_be_a_person_of_the_act(tree):
    door(tree, lock={"key": "pie"}, kept_by=["ghost"])
    one(tree, "the shed door", "kept_by ghost is no person of the act")


def test_a_story_lock_needs_a_key_or_a_keeper(tree):
    door(tree, lock={"key": None})
    one(tree, "the shed door", "nothing opens it")


def test_a_quest_done_when_a_door_is_unlocked(tree):
    door(tree, lock={"key": None}, kept_by=["folio"])
    for name in ("E3", "the shed door"):
        change_act(tree, lambda act, name=name: act["quests"][0].update(done={"unlocked": name}))
        assert problems(tree) == []


def test_a_quest_cannot_wait_for_a_door_nothing_opens(tree):
    door(tree, lock=12)
    change_act(tree, lambda act: act["quests"][0].update(done={"unlocked": "E3"}))
    one(tree, "quest pies", "done unlocked: E3 is no door of the act that a key or its keeper opens")
    change_act(tree, lambda act: act["quests"][0].update(done={"unlocked": "the moon door"}))
    found = check_quests.problems(load(tree[0]))
    assert found == ["quest pies: done unlocked: the moon door is no door of the act that a key or its keeper opens"]
