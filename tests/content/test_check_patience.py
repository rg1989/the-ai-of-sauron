"""The check of an act's `patience` (game/content/check_patience.py): the teller's own words at each mood of the
DM's patience and the accidents that fit its world (docs/notes/patience-design.md section 4). Left out: the
engine's words."""

from dataclasses import replace

from game.content import check_patience
from game.content.load import load
from tests.table.real_world import ROOT, real_content


def with_patience(value):
    content = real_content()
    return replace(content, act=replace(content.act, patience=value))


def test_the_real_campaigns_pass_and_both_give_their_own_words():
    for content in (real_content(), load(ROOT, "karnholt-vale", "the-invitation")):
        assert check_patience.problems(content) == []
        words = content.act.patience
        assert set(words) == {"amused", "irritated", "angry", "fed_up", "mishaps"}
        assert len(words["mishaps"]) >= 3


def test_left_out_is_fine():
    assert check_patience.problems(with_patience(None)) == []


def test_every_key_is_known_and_every_mood_is_a_written_text():
    act = real_content().act.id
    assert check_patience.problems(with_patience({"amused": "a chuckle", "bored": "a yawn"})) == [
        f"act {act}: patience knows amused, irritated, angry, fed_up and mishaps, not 'bored'"
    ]
    assert check_patience.problems(with_patience({"angry": " "})) == [
        f"act {act}: patience angry is empty: write how the teller sounds at that mood, or leave it out"
    ]
    assert check_patience.problems(with_patience({"angry": 3})) == [
        f"act {act}: patience angry is a text (how the teller sounds at that mood), not 3"
    ]


def test_mishaps_are_a_list_of_written_accidents():
    act = real_content().act.id
    assert check_patience.problems(with_patience({"mishaps": "a goose"})) == [
        f"act {act}: patience mishaps is a list of accidents that fit this world, each a text"
    ]
    assert check_patience.problems(with_patience({"mishaps": ["a slipped clog", ""]})) == [
        f"act {act}: patience mishaps is a list of accidents that fit this world, each a text"
    ]


def test_patience_is_an_object():
    act = real_content().act.id
    assert check_patience.problems(with_patience("grumpy")) == [
        f"act {act}: patience is an object (amused, irritated, angry, fed_up, mishaps), not 'grumpy'"
    ]
