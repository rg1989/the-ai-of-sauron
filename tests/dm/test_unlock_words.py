"""The DM's `unlock` (package G1, rule 2): offered, in the contract and the turn prompt, only in an act with a door
that a key or its keeper opens (a story lock), so the Dappled Downs' prompts are unchanged; the turn prompt lists
the zone's doors that stand locked with who keeps them and their key."""

import pytest

from game.dm.acts import apply
from game.dm.acts.base import Ctx
from game.dm.prompt import system_prompt, turn_prompt
from game.table.refusal import Refused
from game.table.stagehand import Stagehand
from tests.dm.fixtures import CONTENT, make_game
from tests.table.real_world import real_content, real_game, real_stage
from tests.table.test_unlock import door_content, stage, unlock

LINE = "- unlock {door}: open a locked door for good: its keeper is near and agrees, or a hero has its key."


def test_an_act_without_story_locks_is_not_offered_unlock():
    assert "- unlock {" not in system_prompt(CONTENT)
    assert "LOCKED DOORS" not in turn_prompt(make_game(), CONTENT, ("roman", "Hello."))
    # The Runaway Bestiary now offers unlock for Underburrow's Toll Gate (X20), kept by Snikk/Fizzwick/Nubbin
    assert LINE in system_prompt(real_content())
    assert "LOCKED DOORS" not in turn_prompt(real_game(), real_content(), ("roman", "Hello."))


def test_unlock_is_refused_where_no_door_opens_by_an_act():
    s = Stagehand(make_game(), CONTENT)
    with pytest.raises(Refused, match="No door of this story opens by an act: leave unlock out."):
        apply(s, "unlock", {"door": "AH13"}, Ctx(hero="roman", said="Open it."))
    with pytest.raises(Refused, match="Nothing in this story opens the night watchman's door: it stays shut."):
        apply(real_stage(), "unlock", {"door": "AH13"}, Ctx(hero="roman", said="Open it."))


def test_an_act_with_a_story_lock_is_offered_unlock():
    assert LINE in system_prompt(door_content())


def test_the_turn_prompt_lists_the_doors_that_stand_locked():
    s = stage()
    text = turn_prompt(s.game, s.content, ("roman", "Hello."))
    assert "LOCKED DOORS (unlock opens one only as its line says):" in text
    assert "- the night watchman's door (AH13): kept by Mayor" in text and "key: pie" in text


def test_an_unlocked_door_is_no_longer_listed():
    s = stage(mayor="AJ14")
    unlock(s)
    assert "- the night watchman's door (AH13): kept by" not in turn_prompt(s.game, s.content, ("roman", "Hello."))
