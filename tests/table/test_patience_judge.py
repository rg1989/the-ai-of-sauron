"""The judge of a player's line (docs/notes/patience-design.md section 1) asks the DM's own model (owner,
2026-11-23: "Just use the main model we use for everything"): one short reply {"score": 0..3}, 0 plays the story
.. 3 breaks the game, leaning lower when in doubt; no judge, a failed ask or an unreadable answer is 0."""

from game.dm.brain import BrainError
from game.dm.fake import FakeBrain
from game.rules import patience
from game.table import patience_judge
from tests.table.mature_act import mature_stage
from tests.table.real_world import real_stage

LINE = "I moon the baker and yell potato"


def judged_stage(*replies):
    stage = real_stage()
    stage.judge = FakeBrain(*replies)
    stage.line("narrator", "Maple dusts flour from her apron.")
    return stage


def test_one_short_ask_of_the_dms_model_with_the_four_levels():
    stage = judged_stage({"score": 2})
    assert patience_judge.score(stage, "roman", LINE) == 2
    system, _ = stage.judge.calls[0]
    assert patience.INSTRUCTIONS in system and "When in doubt, answer lower." in system
    assert all(f"{n}: {level}" in system for n, level in enumerate(patience.CRITERIA))
    assert '{"score":' in system


def test_the_judge_reads_the_story_the_place_who_is_here_the_last_lines_and_the_words():
    stage = judged_stage({"score": 0})
    patience_judge.score(stage, "roman", LINE)
    state = stage.judge.calls[0][1]
    act = stage.content.act
    assert act.name in state and act.tone in state
    assert "Thimblewick" in state
    assert "Maple dusts flour from her apron." in state
    assert f'Roman\'s player typed: "{LINE}"' in state
    assert "Nib" in state  # beside the heroes on Well Lane
    assert patience.MATURE not in state


def test_a_mature_act_tells_the_judge_that_flirting_and_explicit_talk_are_the_story():
    stage = mature_stage()
    stage.judge = FakeBrain({"score": 0})
    patience_judge.score(stage, "roman", "I kiss Maple slowly and whisper what I want tonight")
    assert patience.MATURE in stage.judge.calls[0][1]


def test_in_doubt_the_score_is_lower():
    assert patience_judge.score(judged_stage({"score": 1.5}), "roman", LINE) == 1
    assert patience_judge.score(judged_stage({"score": 0.5}), "roman", LINE) == 0


def test_no_judge_a_failed_ask_or_an_unreadable_answer_is_zero():
    stage = real_stage()
    assert stage.judge is None and patience_judge.score(stage, "roman", LINE) == 0
    assert patience_judge.score(judged_stage(), "roman", LINE) == 0  # no reply left: BrainError
    assert patience_judge.score(judged_stage(BrainError("down")), "roman", LINE) == 0
    assert patience_judge.score(judged_stage({"score": "lots"}), "roman", LINE) == 0
    assert patience_judge.score(judged_stage({"other": 3}), "roman", LINE) == 0


def test_a_trial_keeps_the_judge():
    stage = judged_stage({"score": 1})
    assert stage.fork().judge is stage.judge
