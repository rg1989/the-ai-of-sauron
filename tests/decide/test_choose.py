"""choose(answer, rng, floor): drop the unlikely options, renormalise, roll (docs/decisions.md section 1)."""

import random

from game.decide.choose import choose


class Roll:
    def __init__(self, *values):
        self.values = list(values)

    def random(self):
        return self.values.pop(0)


ANSWER = {"type": "choice", "choice": "a0", "probabilities": {"a0": 0.6, "a1": 0.3, "a2": 0.07, "a3": 0.03}}


def test_a_low_roll_takes_the_first_option():
    assert choose(ANSWER, Roll(0.0)) == "a0"


def test_options_under_the_floor_are_dropped_and_the_rest_renormalised():
    # kept: a0 0.6, a1 0.3, a2 0.07 (sum 0.97); a3 (0.03) is under 0.05
    assert choose(ANSWER, Roll(0.6 / 0.97 - 0.001)) == "a0"
    assert choose(ANSWER, Roll(0.6 / 0.97 + 0.001)) == "a1"
    assert choose(ANSWER, Roll(0.9 / 0.97 + 0.001)) == "a2"
    assert choose(ANSWER, Roll(0.9999)) == "a2"  # never a3


def test_a_seeded_rng_gives_the_same_pick_every_time():
    picks = [choose(ANSWER, random.Random(7)) for _ in range(3)]
    assert picks == [picks[0]] * 3
    assert picks[0] in {"a0", "a1", "a2"}


def test_the_roll_is_not_the_top_option_by_default():
    rng = random.Random(1)
    picks = {choose(ANSWER, rng) for _ in range(200)}
    assert picks == {"a0", "a1", "a2"}


def test_every_option_under_the_floor_falls_back_to_the_models_choice():
    answer = {"choice": "a1", "probabilities": {"a0": 0.02, "a1": 0.03}}
    assert choose(answer, Roll(0.5)) == "a1"


def test_a_broken_answer_is_none():
    assert choose({}, Roll(0.5)) is None
    assert choose({"probabilities": "x"}, Roll(0.5)) is None
    assert choose(None, Roll(0.5)) is None


def test_a_choice_that_is_not_text_is_no_choice():
    answer = {"choice": ["a0"], "probabilities": {"a0": 0.01, "a1": 0.02}}
    assert choose(answer, random.Random(1)) is None
