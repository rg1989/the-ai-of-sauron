"""An act still refused after the repair (play-1: three of three "talk instead of attacking" tries ended in the toast
"The DM lost the thread" after 12-29 s). The repair is shown its own refused reply, and an act that still fails
cuts the reply there: the steps before it stay, except the lines that tell of the act's own figures (they may tell
it as done); nothing after it is kept. Only when nothing is left is the answer a toast.
"""

from game.dm.fake import FakeBrain
from game.dm.turn import LOST, answer
from tests.table.real_world import real_content, real_stage


def say(by: str, text: str) -> dict:
    return {"say": {"by": by, "text": text, "mood": ""}}


def do(act: str, **fields) -> dict:
    return {"do": {"act": act, **fields}}


def reply(*steps) -> dict:
    return {"steps": list(steps), "uses_action": False}


BOLT = reply(
    say("narrator", "The lane holds its breath."),
    say("nib", "Never!"),
    say("narrator", "Nib bunches up to run."),
    do("walk", who="nib", to="the moon"),
    say("narrator", "Nib sprints off over the cobbles."),
)


def test_the_repair_round_is_shown_the_reply_that_was_refused():
    brain = FakeBrain(BOLT, BOLT)
    answer(real_stage(), real_content(), brain, "roman", "Boo!")
    repair = brain.calls[1][1]
    assert "YOUR REPLY THAT WAS REFUSED:" in repair
    assert "the moon" in repair


def test_an_act_refused_twice_cuts_the_reply_before_it_and_keeps_the_rest():
    stage = real_stage()
    out = answer(stage, real_content(), FakeBrain(BOLT, BOLT), "roman", "Boo!")
    assert not out.failed
    texts = [e.get("text") for e in out.events if e["kind"] == "line"]
    assert texts == ["The lane holds its breath."]
    assert LOST not in [e.get("text") for e in out.events]
    assert any("the moon" in d or "step 4" in d for d in out.dropped)
    assert stage.game.figures["nib"].cell == (10, 22)


def test_acts_before_the_refused_one_stay_done():
    stage = real_stage()
    both = reply(
        say("narrator", "Gorp waves cheerily."),
        do("emote", who="gorp", emote="wave"),
        do("walk", who="nib", to="the moon"),
    )
    out = answer(stage, real_content(), FakeBrain(both, both), "roman", "Hello there!")
    assert not out.failed
    assert [e.get("cue") for e in out.events if e["kind"] == "cue"] == ["emote"]


def test_a_parse_error_in_an_earlier_step_keeps_raw_step_numbers_for_refused_and_cut():
    stage = real_stage()
    misaligned = reply(
        say("narrator", "   "),  # step 1: fails parse
        say("narrator", "The lane holds its breath."),  # step 2: valid say
        do("walk", who="nib", to="the moon"),  # step 3: fails act
    )
    brain = FakeBrain(misaligned, misaligned)
    out = answer(stage, real_content(), brain, "roman", "Boo!")
    assert not out.failed
    assert "REFUSED: step 3:" in brain.calls[1][1]
    assert [e.get("text") for e in out.events if e["kind"] == "line"] == ["The lane holds its breath."]
