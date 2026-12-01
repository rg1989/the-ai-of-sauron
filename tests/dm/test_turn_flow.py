"""The flow of one DM answer (docs/integration.md section 5): the repair round, what is dropped, the check limit,
the brain failing, the player's words, and what the result tells the caller."""

import logging

from game.dm.brain import BrainError
from game.dm.fake import FakeBrain
from game.dm.turn import LOST, answer
from tests.dm.test_turn import do, reply, say
from tests.rules.boards import Dice
from tests.table.real_world import kinds_of, real_content, real_stage


def ticks(*times: float):
    values = iter(times)
    return lambda: next(values)


def test_what_still_fails_after_the_repair_is_dropped_and_logged(caplog):
    stage = real_stage()
    bad = reply(say("scratch", "Oi!"), say("nib", "Mine!", "squeaky"))
    brain = FakeBrain(bad, bad)
    with caplog.at_level(logging.WARNING, logger="game.dm.turn"):
        out = answer(stage, real_content(), brain, "roman", "Hello?")
    assert out.calls == 2
    assert [e["by"] for e in out.events] == ["nib"]
    assert out.dropped and out.dropped[0].startswith("step 1:")
    assert "dropped step 1:" in caplog.text


def test_a_reply_with_a_broken_shape_is_repaired_too():
    stage = real_stage()
    brain = FakeBrain({"steps": "nope"}, reply(say("nib", "Mine!")))
    out = answer(stage, real_content(), brain, "roman", "Hello?")
    assert out.calls == 2 and kinds_of(out.events) == ["line"]


def test_at_most_two_checks_an_answer():
    stage = real_stage(Dice(10, 10))
    check = do("check", who="nina", skill="persuasion", dc=12, why="talk")
    brain = FakeBrain(reply(check), reply(check), reply(check), reply(say("nib", "Enough!")))
    out = answer(stage, real_content(), brain, "nina", "I keep talking.")
    assert kinds_of(out.events) == ["roll", "roll", "line"]
    assert "No more checks" in brain.calls[3][1]
    assert out.calls == 4


def test_the_brain_failing_is_one_toast_and_nothing_else_changes():
    stage = real_stage()
    before = stage.game.figures["nib"].cell
    out = answer(stage, real_content(), FakeBrain(BrainError("timeout")), "roman", "Hello?")
    assert out.events == [{"kind": "toast", "text": LOST}] and out.failed is True
    assert stage.game.figures["nib"].cell == before and stage.game.log == []


def test_the_brain_failing_on_the_check_hop_keeps_nothing_of_the_answer():
    stage = real_stage(Dice(10))
    brain = FakeBrain(
        reply(say("narrator", "Nina leans in."), do("check", who="nina", skill="persuasion", dc=12, why="talk")),
        BrainError("timeout"),
    )
    out = answer(stage, real_content(), brain, "nina", "I ask nicely.")
    assert kinds_of(out.events) == ["toast"] and stage.game.log == []


def test_the_players_words_are_never_linted():
    stage = real_stage()
    brain = FakeBrain(reply(say("narrator", "Nib blinks.")))
    out = answer(stage, real_content(), brain, "roman", "I put on my sunglasses and wave at Scratch.")
    assert out.calls == 1 and kinds_of(out.events) == ["line"]
    assert "I put on my sunglasses and wave at Scratch." in brain.calls[0][1]


def test_an_instruction_instead_of_words():
    stage = real_stage()
    brain = FakeBrain(reply(say("narrator", "Gorp claws at Roman and misses.")))
    answer(stage, real_content(), brain, None, None, instruction="Tell the creatures' turns in one line each.")
    assert "NOW: Tell the creatures' turns" in brain.calls[0][1]


def test_end_turn_and_uses_action_tell_the_caller_and_the_steps_stop():
    stage = real_stage(Dice(20, 1, 1, 1))
    stage.start_fight(["nib", "gorp"])
    stage.take()
    brain = FakeBrain(reply(say("narrator", "Roman bows."), do("end_turn"), say("narrator", "Never told.")))
    out = answer(stage, real_content(), brain, "roman", "I'm done, end my turn.")
    assert out.end_turn is True and kinds_of(out.events) == ["line"]
    talk = FakeBrain(reply(say("nib", "Eep!", "scared"), uses_action=True))
    assert answer(stage, real_content(), talk, "roman", "I growl at Nib.").used_action is True


def test_outside_a_fight_no_action_is_used():
    stage = real_stage()
    talk = FakeBrain(reply(say("nib", "Eep!"), uses_action=True))
    assert answer(stage, real_content(), talk, "roman", "I growl at Nib.").used_action is False


def test_a_dm_walk_never_dashes_only_the_walk_command_does():
    stage = real_stage(Dice(20, 1, 1, 1))
    stage.start_fight(["nib", "gorp"])
    stage.take()
    run = reply(say("narrator", "Roman runs for the corner!"), do("walk", who="roman", to="E28"))
    brain = FakeBrain(run, run)
    out = answer(stage, real_content(), brain, "roman", "I run for the corner!")
    assert out.failed and "out of reach" in brain.calls[1][1]
    assert stage.game.fight.action_used is False


def test_the_result_counts_the_calls_and_the_seconds():
    stage = real_stage()
    brain = FakeBrain(reply(say("scratch", "Oi!")), reply(say("nib", "Mine!")))
    out = answer(stage, real_content(), brain, "roman", "Hello?", clock=ticks(100.0, 100.0, 101.0, 102.5))
    assert out.calls == 2 and out.seconds == 2.5
