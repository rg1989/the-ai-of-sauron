"""An act's voice (docs/notes/act-voice.md): its `role` loads and the check holds it (game/content/check_voice.py),
on a content tree in tmp_path. An act that names no role loads with none (the DM is told today's role)."""

from game.content.load import load
from tests.content.test_check import change_act, one, problems

GRAVE = "You are the Dungeon Master of a grave gothic tale: a low voice by candlelight."


def test_an_act_without_a_role_loads_with_none(tree):
    assert load(tree[0]).act.role is None


def test_an_act_s_role_loads_and_passes_the_check(tree):
    change_act(tree, lambda act: act.update(role=GRAVE))
    assert load(tree[0]).act.role == GRAVE
    assert problems(tree) == []


def test_a_role_that_is_there_is_written(tree):
    change_act(tree, lambda act: act.update(role="  "))
    one(tree, "act test-act: the role is empty")
    change_act(tree, lambda act: act.update(role=["You are"]))
    one(tree, "act test-act: the role is a text")
