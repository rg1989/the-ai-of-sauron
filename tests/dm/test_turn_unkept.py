"""What an answer does when its acts cannot be done (review findings): the board stays the only truth.

- An act that still fails after the repair, and after the last call that asks to leave it out, drops the whole
  reply: its lines told it as done.
- A code bug in an act is a bug (it raises), not a DM mistake to repair.
- One answer has a time limit: no new brain call past ANSWER_LIMIT seconds.
"""

import json
import random

import pytest

from game.dm.fake import FakeBrain
from game.dm.turn import ANSWER_LIMIT, LOST, answer
from game.table import stage_things
from tests.table.real_world import real_content, real_stage

FAR = {"roman": "C3", "nina": "J23"}


def say(by: str, text: str) -> dict:
    return {"say": {"by": by, "text": text, "mood": ""}}


def do(act: str, **fields) -> dict:
    return {"do": {"act": act, **fields}}


def reply(*steps) -> dict:
    return {"steps": list(steps), "uses_action": False}


def test_a_give_refused_twice_takes_its_lines_with_it():
    stage = real_stage(heroes=FAR)
    toss = reply(
        say("narrator", "Gorp tosses his pie to Roman, who catches it."),
        do("give", item="pie", **{"from": "gorp"}, to="roman"),
    )
    # the repair, then the last call (the cut would leave no line), both send the same give
    out = answer(stage, real_content(), FakeBrain(toss, toss, toss), "roman", "Gorp, throw me a pie!")
    assert out.failed and out.calls == 3
    assert "catches" not in json.dumps(out.events)
    assert [e["text"] for e in out.events if e["kind"] == "toast"] == [LOST]
    assert "pie" not in [held.item for held in stage.game.figures["roman"].holds.values()]


def test_a_flee_refused_twice_is_not_told_as_done():
    stage = real_stage()
    dive = reply(say("narrator", "Nib sprints for the old well and dives in!"), do("walk", who="nib", to="the moon"))
    out = answer(stage, real_content(), FakeBrain(dive, dive), "roman", "Boo!")
    assert out.failed and "dives" not in json.dumps(out.events)
    assert stage.game.figures["nib"].cell == (10, 22)


def test_an_act_in_an_engine_ask_is_dropped_at_once_and_changes_nothing():
    stage = real_stage(heroes={"roman": "J25", "nina": "K25"})
    down = reply(say("narrator", "The lane falls quiet."), do("travel", exit="J26"))
    out = answer(stage, real_content(), FakeBrain(down, down), None, None, "The fight is over.")
    assert not out.failed and not out.travelled and out.calls == 1
    assert stage.game.zone == "thimblewick"


def test_a_repair_that_drops_only_a_bad_line_keeps_the_rest():
    stage = real_stage()
    brain = FakeBrain(
        reply(say("scratch", "Oi!"), say("narrator", "The lane is quiet.")),
        reply(say("scratch", "Oi!"), say("narrator", "The lane is quiet.")),
    )
    out = answer(stage, real_content(), brain, "roman", "Hello?")
    assert not out.failed
    assert [e["text"] for e in out.events] == ["The lane is quiet."]


def test_a_code_bug_in_an_act_raises_and_is_not_a_dm_mistake(monkeypatch):
    def broken(stage, item, frm, to):
        raise KeyError("a bug")

    monkeypatch.setattr(stage_things, "give", broken)
    stage = real_stage()
    brain = FakeBrain(reply(do("give", item="pie", **{"from": "gorp"}, to="nib")))
    with pytest.raises(KeyError):
        answer(stage, real_content(), brain, "roman", "Gorp, give Nib your pie.")


class Ticking:
    """A clock the brain moves on."""

    def __init__(self):
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class SlowChecks(FakeBrain):
    def __init__(self, clock: Ticking):
        super().__init__()
        self.clock = clock

    def reply(self, system: str, user: str) -> dict:
        self.calls.append((system, user))
        self.clock.now += 40
        return reply(say("scratch", "Oi!"), do("check", who="roman", skill="athletics", dc=10, why="climb"))


def test_an_answer_makes_no_new_brain_call_past_its_time_limit():
    clock = Ticking()
    brain = SlowChecks(clock)
    out = answer(real_stage(random.Random(1)), real_content(), brain, "roman", "I climb", clock=clock)
    assert len(brain.calls) == int(ANSWER_LIMIT // 40) + 1 < 6
    assert out.failed and out.calls == len(brain.calls)
