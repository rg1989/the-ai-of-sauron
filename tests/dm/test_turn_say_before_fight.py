"""A line before the DM's own fight or attack act is linted as in a fight (review of 2026-11-15): with no fight on
yet, "Nib knocks Nina flat. Nina is down!" passed the lint, and the fight act after it then started the fight with
Nina standing."""

from game.dm.fake import FakeBrain
from game.dm.turn import answer
from tests.dm.test_turn import ROMAN_FIRST, do, reply, say
from tests.rules.boards import Dice
from tests.table.real_world import real_content, real_stage

DOWN = "Nib leaps from the hedge. Nina is down!"


def test_a_standing_hero_told_down_before_the_dms_fight_act_is_refused():
    stage = real_stage(Dice(*ROMAN_FIRST, *ROMAN_FIRST))  # the first reply's fight act is tried too, then thrown away
    brain = FakeBrain(
        reply(say("narrator", DOWN), do("fight", **{"with": ["nib", "gorp"]})),
        reply(say("narrator", "Nib leaps from the hedge!"), do("fight", **{"with": ["nib", "gorp"]})),
    )
    out = answer(stage, real_content(), brain, "roman", "I shout at the thieves and square up!")
    assert "Nina is not down" in brain.calls[1][1]
    spoken = [e["text"] for e in out.events if e["kind"] == "line"]
    assert spoken == ["Nib leaps from the hedge!"]
    assert stage.game.fight is not None


def test_the_same_words_with_no_fight_act_in_the_reply_are_left_alone():
    # outside a fight nobody's health is at stake: the aftermath tells who was knocked silly after they got up
    stage = real_stage(Dice(*ROMAN_FIRST))
    brain = FakeBrain(reply(say("narrator", "Nina is down by the well, peering in.")))
    out = answer(stage, real_content(), brain, "roman", "Where is Nina?")
    assert [e["text"] for e in out.events if e["kind"] == "line"] == ["Nina is down by the well, peering in."]
