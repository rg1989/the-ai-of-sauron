"""The DM's role is an act setting (docs/notes/act-voice.md): an act's `role` says who tells the story and how it
speaks, as the system prompt's first words; the voice rules after it stay. An act without one is told today's role
word for word."""

from dataclasses import replace

from game.dm.prompt import system_prompt
from tests.dm.fixtures import CONTENT

TODAY = (
    "You are the Dungeon Master of a gentle, funny game for friends: a warm storybook narrator who plays every\n"
    "person and creature. Players speak for their heroes; you tell the world's answer.\n"
    "VOICE: natural, vivid spoken lines"
)
GRAVE = (
    "You are the Dungeon Master of a grave gothic tale for grown-ups: a low, unhurried voice by candlelight\n"
    "  that plays every person and creature, and never jokes while something is at stake."
)


def with_role(role):
    return replace(CONTENT, act=replace(CONTENT.act, role=role))


def test_an_act_without_a_role_is_told_today_s_role():
    assert system_prompt(CONTENT).startswith(TODAY)
    assert system_prompt(with_role(None)) == system_prompt(CONTENT)


def test_an_act_s_role_comes_first_in_one_line_and_the_voice_rules_stay():
    text = system_prompt(with_role(GRAVE))
    first = text.splitlines()[0]
    assert first == " ".join(GRAVE.split()) + " Players speak for their heroes; you tell the world's answer."
    assert text.splitlines()[1].startswith("VOICE: natural, vivid spoken lines suited to the speaker.")
    assert "gentle, funny" not in text and "storybook narrator" not in text


def test_people_are_told_to_talk_in_plain_everyday_english_in_every_act():
    """The owner, 2026-11-23: Luca's "That's not a lord. That's a debt being hidden." and "the truth to your face"
    (lifted from his notes) read as no English he had heard. Every act's people talk plainly."""
    for content in (CONTENT, with_role(GRAVE)):
        text = system_prompt(content)
        assert "plain, everyday English" in text
        assert "never reuse the wording of their notes" in text
