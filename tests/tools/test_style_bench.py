"""The DM slider bench (tools/style_bench.py): the same moment answered at a slider's bottom and top, each answer
rated 0..4 on that slider by a grader; a slider works when its top rates clearly above its bottom. No network: a
fake brain plays both the DM and the grader."""

from game.dm.fake import FakeBrain
from tests.table.mature_act import mature_stage
from tools import style_bench

SAID = {"steps": [{"say": {"by": "narrator", "text": "The fire crackles.", "mood": "calm"}}], "uses_action": False}


def test_a_slider_works_when_its_top_rates_clearly_above_its_bottom():
    assert style_bench.verdict([0, 1], [3, 4]) == (0.5, 3.5, "works")
    assert style_bench.verdict([1, 1], [2, 3]) == (1.0, 2.5, "weak")
    assert style_bench.verdict([1, 2], [2, 2]) == (1.5, 2.0, "fails")
    assert style_bench.verdict([], [3]) == (None, 3.0, "fails")


def test_each_answer_is_rated_by_the_grader_on_that_slider_s_scale():
    stage = mature_stage()
    dm = FakeBrain(SAID, SAID)
    grader = FakeBrain({"level": 1}, {"level": 4})
    levels = style_bench.rated(stage.game, stage.content, dm, grader, "humour", 4, runs=2, hero="roman")
    assert levels == [1, 4]
    system, user = grader.calls[0]
    assert "Humour" in system and "Silly" in system and '{"level":' in system
    assert "The fire crackles." in user and style_bench.LINES["humour"] in user
    assert "STYLE FOR THIS REPLY" in dm.calls[0][1] and "- Humour (Silly)" in dm.calls[0][1]


def test_an_unreadable_grade_or_a_failed_answer_is_left_out():
    stage = mature_stage()
    dm = FakeBrain(SAID, SAID)
    grader = FakeBrain({"level": "lots"}, {"level": 2})
    assert style_bench.rated(stage.game, stage.content, dm, grader, "gore", 0, runs=2, hero="roman") == [2]


def test_the_adult_case_is_asked_inside_an_open_interlude_with_the_nearest_courted_person():
    stage = mature_stage()
    game = style_bench.moment(stage.game, stage.content, "adult", 4, "roman")
    assert game.style["adult"] == 4
    person = game.interlude["with"][0]
    assert game.bonds[person]["roman"] == "lover" and game.interlude["hero"] == "roman"
    assert stage.game.interlude is None  # the save itself is left as it was


def test_the_report_never_prints_the_adult_answers():
    lines = style_bench.report({"adult": ([0], [4]), "gore": ([0], [3])}, {"adult": ["x" * 40], "gore": ["blood"]})
    text = "\n".join(lines)
    assert "Adult content" in text and "Gore" in text and "works" in text
    assert "x" * 40 not in text and "blood" in text


def test_the_report_runs_when_no_answers_are_kept():
    """The first live run crashed here: without --show each slider's texts are None."""
    assert style_bench.report({"gore": ([0], [3])}, {"gore": None})[0].endswith("works")
