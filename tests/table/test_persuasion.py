"""Persuasion (docs/decisions.md section 6): with the player's words on the stage, a persuasion, deception or
intimidation check asks how convincing they were; 1.5 or more gives advantage, with its note on the roll."""

import random

import pytest

from game.decide.fake import FakeDecider
from tests.table.real_world import real_stage
from tests.table.sorting_tables import BY_MAPLE, OTHER, Sorts, close, heard, says, score, sorting_table
from tests.table.tables import Echo, do, reply, say

NOTE = "a convincing argument"
WORDS = "Mayor, the pies are for the festival: the whole village will thank you!"


def staged(decider, said=("roman", WORDS)):
    stage = real_stage(rng=random.Random(5))
    stage.decider = decider
    stage.said = said
    return stage


def roll_of(stage) -> dict:
    return next(e for e in stage.events if e["kind"] == "roll")


def test_a_strong_argument_gives_advantage_and_says_so_on_the_roll():
    decider = FakeDecider({"convincing": score(1.8, 3)})
    stage = staged(decider)
    stage.check("roman", "persuasion", 12, "to calm the Mayor")
    roll = roll_of(stage)
    assert NOTE in roll["notes"]
    assert len(roll["dice"]) == 2  # advantage: two d20s
    model, state, questions = decider.calls[0]
    assert model == "clef"
    asked = questions["convincing"]
    assert asked["type"] == "score" and asked["criteria"] == ["weak", "fair", "strong"]
    assert asked["instructions"] == "How convincing is what Roman said, for this: to calm the Mayor?"
    assert WORDS in state


@pytest.mark.parametrize("skill", ["deception", "intimidation", "Persuasion"])
def test_deception_and_intimidation_ask_too(skill):
    decider = FakeDecider({"convincing": score(2.0, 3)})
    stage = staged(decider)
    stage.check("roman", skill, 12, "to get past")
    assert NOTE in roll_of(stage)["notes"]


def test_a_fair_argument_is_a_plain_roll_and_a_weak_one_is_not_punished():
    for value in (1.4, 0.0):
        decider = FakeDecider({"convincing": score(value, 3)})
        stage = staged(decider)
        stage.check("roman", "persuasion", 12, "to calm the Mayor")
        roll = roll_of(stage)
        assert len(roll["dice"]) == 1 and NOTE not in roll.get("notes", [])
        assert len(decider.calls) == 1


def test_no_ask_for_another_skill_without_words_or_for_another_hero():
    decider = FakeDecider({"convincing": score(2.0, 3)})
    staged(decider).check("roman", "athletics", 12, "to climb")
    staged(decider, said=None).check("roman", "persuasion", 12, "to calm the Mayor")
    staged(decider).check("nina", "persuasion", 12, "to calm the Mayor")  # Roman's words are not Nina's argument
    assert decider.calls == []


def test_no_decider_or_a_failed_ask_is_a_plain_roll():
    stage = staged(None)
    stage.check("roman", "persuasion", 12, "to calm the Mayor")
    assert len(roll_of(stage)["dice"]) == 1
    stage = staged(FakeDecider())
    stage.check("roman", "persuasion", 12, "to calm the Mayor")
    assert len(roll_of(stage)["dice"]) == 1


def test_a_fork_keeps_the_words():
    stage = staged(None)
    assert stage.fork().said == ("roman", WORDS)


def test_the_answer_puts_the_players_words_on_the_stage_for_the_dms_check(tmp_path):
    check = do("check", who="roman", skill="persuasion", dc=12, why="to win Maple over")
    brain = Echo(reply(check), reply(say("maple", "Oh, go on then!", "warm")))
    decider = Sorts(OTHER, then=[{"convincing": score(2.0, 3)}, {"maple": score(3.0)}])
    table, _, q = sorting_table(tmp_path, decider, heroes=BY_MAPLE, brain=brain)
    try:
        says(table, "Maple, one pie for the festival and we will sing your praises in every lane!")
        roll = next(b for b in heard(q) if b["kind"] == "roll")
        assert NOTE in roll["notes"]
        assert "sing your praises" in decider.calls[1][1]
    finally:
        close(table)
