"""The DM's patience, the count (docs/notes/patience-design.md section 2): a judged line adds its score, a line that
plays the story takes two points off, the count stays between 0 and MOST, and the mood follows the count."""

from game.rules import patience
from game.state.model import Game


def test_a_score_adds_and_a_zero_takes_one_off_never_below_zero():
    assert patience.counted(0, 2) == 2
    assert patience.counted(2, 3) == 5
    assert patience.counted(5, 0) == 3
    assert patience.counted(1, 0) == 0
    assert patience.counted(0, 0) == 0


def test_the_count_stays_at_most_ten():
    assert patience.MOST == 10
    assert patience.counted(9, 3) == 10


def test_each_count_has_its_mood():
    moods = [patience.mood(points) for points in range(11)]
    assert moods == ["calm"] + ["amused"] * 2 + ["irritated"] * 3 + ["angry"] * 3 + ["fed_up"] * 2


def test_a_hero_with_no_count_is_calm():
    game = Game(id="g", world="w", act="a", zone="z")
    assert patience.mood_of(game, "roman") == "calm"
    game.patience["roman"] = 4
    assert patience.mood_of(game, "roman") == "irritated"
    assert patience.mood_of(game, "nina") == "calm"


def test_a_mishap_is_due_only_from_fed_up_and_only_on_a_crude_or_breaking_line():
    assert patience.mishap_due(9, 2)
    assert patience.mishap_due(10, 3)
    assert not patience.mishap_due(10, 1)  # a harmless joke never costs
    assert not patience.mishap_due(8, 3)  # angry is the open warning: the mishap comes on the next line
    assert not patience.mishap_due(10, 0)


def test_the_score_leans_lower_when_in_doubt():
    assert patience.rounded(0.0) == 0
    assert patience.rounded(0.55) == 0
    assert patience.rounded(0.7) == 1
    assert patience.rounded(1.5) == 1
    assert patience.rounded(2.65) == 3
    assert patience.rounded(9.0) == 3
    assert patience.rounded(-1.0) == 0


def test_the_kinds_of_mishap_have_no_coins_since_heroes_hold_none():
    assert patience.KINDS == ("cold", "jinx", "hurt")


def test_the_judge_is_told_a_plain_move_plays_the_story():
    """The owner's Karnholt save, 2026-11-23: "I go into the inn." scored 1 and "Let's go to the inn and get some
    sleep." 2 on live Clef, as high as licking the well, and the DM mocked the walk. Going somewhere, resting or
    leaving a talk is 0, and no criterion calls a line "pointless for this scene"."""
    assert "Going somewhere" in patience.INSTRUCTIONS and "leaving a talk" in patience.INSTRUCTIONS
    assert not any("pointless" in criterion for criterion in patience.CRITERIA)
