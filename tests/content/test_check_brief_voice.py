"""The checks of an act's `brief` (game/content/check_brief.py) and of a person's or a kind's `voice_of`
(game/content/check_voice_of.py)."""

from dataclasses import replace

from game.content import check_brief, check_voice_of
from tests.table.real_world import real_content


def test_the_real_content_passes():
    assert check_brief.problems(real_content()) == []
    assert check_voice_of.problems(real_content()) == []


def test_a_brief_is_near_or_left_out():
    content = real_content()
    near = replace(content, act=replace(content.act, brief="near"))
    assert check_brief.problems(near) == []
    far = replace(content, act=replace(content.act, brief="all"))
    assert check_brief.problems(far) == [
        f'act {content.act.id}: brief is "near" (the turn prompt tells what the people near the heroes know) '
        "or left out, not 'all'"
    ]


def test_a_voice_of_is_none_or_few():
    content = real_content()
    nib = replace(content.act.people["nib"], voice_of="some")
    people = {**content.act.people, "nib": nib}
    kinds = {**content.kinds, "kobold": {**content.kinds["kobold"], "voice_of": "loud"}}
    bad = replace(content, act=replace(content.act, people=people), kinds=kinds)
    assert check_voice_of.problems(bad) == [
        'kind kobold: voice_of is "none" (no words) or "few" (four words at most) or left out, not \'loud\'',
        'nib: voice_of is "none" (no words) or "few" (four words at most) or left out, not \'some\'',
    ]
