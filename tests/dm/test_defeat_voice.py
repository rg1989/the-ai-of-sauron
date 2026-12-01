"""No comic word of the first story leaks into a dark act's fixed DM texts (docs/notes/act-voice.md): the reply's
examples and the rule about invented people come from the act's defeat mode (game/rules/defeat.py). A catch act
reads exactly as before; a slay act names no first-story figure, item or kind and is told plainly."""

from dataclasses import replace

from game.dm.prompt import contract, system_prompt
from tests.dm.fixtures import CONTENT

SLAY = replace(CONTENT, act=replace(CONTENT.act, defeat="slay", house_rules=("Death is real here.",)))
FIRST_STORY = ("nib", "gorp", "roman", "pie", "squeal", "kobold", "kindly", "storybook", "funny", "silly")


def absolute_part(text: str) -> str:
    return text.split("ABSOLUTE RULES", 1)[1]


def test_a_catch_act_keeps_today_s_examples_and_invented_rule():
    assert '"text": "A crash and a squeal!", "mood": "bright"' in contract(CONTENT)
    assert '{"do": {"act": "catch", "who": "gorp", "how": "befriend"}}' in contract(CONTENT)
    rule = 'Someone a player invents ("a kobold in the bush") is not there: say so kindly, or spawn it.'
    assert absolute_part(system_prompt(CONTENT)).rstrip().endswith(rule)


def test_a_slay_act_s_examples_name_nothing_of_the_first_story():
    examples = contract(SLAY).split("Examples", 1)[1].lower()
    assert '"act": "catch"' in examples and '"how": "befriend"' in examples  # laying to rest is shown
    assert [word for word in FIRST_STORY if word in examples] == []


def test_a_slay_act_is_told_plainly_of_people_a_player_invents():
    rule = absolute_part(system_prompt(SLAY)).lower()
    assert "a player invents" in rule and "is not there" in rule
    assert [word for word in FIRST_STORY if word in rule] == []
