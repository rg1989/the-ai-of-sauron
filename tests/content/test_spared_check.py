"""A person of an act may say `"spared": "<one sentence>"` (package G1, rule 1): nobody can harm them. The loader
keeps the sentence (default ""); the check wants one sentence, and a side that never fights (friend or neutral):
a spared foe would start fights it can never join (game/content/check_spared.py)."""

import random

from game.content import check_spared
from game.content.load import load
from game.rules import fight
from game.state.model import Fight
from tests.content.test_check import change_act, nib, problems
from tests.table.real_world import real_game
from tests.table.test_spared_stage import LINE, spared_content


def folio(act) -> dict:
    return next(person for person in act["people"] if person["id"] == "folio")


def test_a_person_is_not_spared_by_default(tree):
    assert all(person.spared == "" for person in load(tree[0]).act.people.values())


def test_a_spared_friend_loads_its_sentence_and_passes(tree):
    change_act(tree, lambda act: folio(act).update(spared=LINE))
    assert load(tree[0]).act.people["folio"].spared == LINE
    assert problems(tree) == []


def test_spared_is_one_sentence():
    for bad in ("   ", 3):  # "" is the default: not spared
        found = check_spared.problems(spared_content(bad))
        assert found == [f"maple: spared is one sentence a player reads when a blow is refused, not {bad!r}"]


def test_a_spared_person_never_fights(tree):
    change_act(tree, lambda act: nib(act).update(spared=LINE))
    found = check_spared.problems(load(tree[0]))
    assert found == ["nib: a spared person is a friend or neutral (they never fight), not foe"]


def test_a_spared_figure_never_joins_a_fight():
    content, game = spared_content(), real_game({"roman": "W24", "nina": "V24"})
    game.fight = Fight(order=["roman", "nib"], inits={"roman": 10, "nib": 5})
    assert fight.join(game, "maple", random.Random(1), content) is False
    assert "maple" not in game.fight.order and game.figures["maple"].side == "neutral"
