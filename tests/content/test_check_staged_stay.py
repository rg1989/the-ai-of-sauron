"""A person a cutscene brings beside the heroes stays there (game/content/check_staged_stay.py). Owner, 2026-11-22:
"a guy comes into frame, says a couple of words, and then goes away. Who is this guy? Why is he going away?"
Either he stays, or the cutscene waits where he stands ({"meet": "<id>"}); a walk away needs the story's `why`."""

from dataclasses import replace

from game.content import check_staged_stay
from game.content.load import load
from tests.table.real_world import ROOT, real_content


def test_both_campaigns_pass():
    assert check_staged_stay.problems(real_content()) == []
    assert check_staged_stay.problems(load(ROOT, act="the-invitation")) == []


def test_a_staged_person_who_walks_off_with_no_why_is_named():
    content = load(ROOT, act="the-invitation")
    scene = next(c for c in content.act.cutscenes if c.stage)
    who = scene.stage[0]["who"]
    bad_scene = replace(scene, after=({"who": who, "walk": (1, 1)},))
    bad = replace(content, act=replace(content.act, cutscenes=(bad_scene,)))
    assert check_staged_stay.problems(bad) == [
        f"cutscene {scene.id}: {who} is brought to the heroes, then walks away with no why: let them stay, or play "
        f'the cutscene where they stand ({{"meet": "{who}"}}), or say the story\'s reason in the walk\'s "why"'
    ]
