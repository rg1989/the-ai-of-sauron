"""Opportunity attacks by foes (game/rules/opportunity.py): a standing foe that a hero walks out of reach of strikes
once at that moment, once a round; not after Disengage, not at a hidden hero; a hero who drops stops there. An
attack's closing step that would provoke one is refused. Real content, Well Lane (Roman L23, Nib K23, Gorp M24)."""

import random

from game.rules import fight
from game.rules.attack import resolve
from game.rules.grid import distance, parse_cell
from game.state.model import Fight
from tests.rules.boards import Dice
from tests.table.real_world import real_content, real_game


def fighting(gorp: str | None = None):
    game = real_game({"roman": "L23", "nina": "B2"})
    if gorp:
        game.figures["gorp"].cell = parse_cell(gorp)
    game.fight = Fight(order=["roman", "nina", "nib", "gorp"])
    fight.begin_turn(game)
    game.difficulty = "standard"
    return game, real_content()


def walk(game, content, goal: str, rng):
    told = []
    found = fight.step(game, content, "roman", goal, rng=rng, on_event=told.append)
    return found, told


def strikes(told) -> list[str]:
    return [event[1]["by"] for event in told if event[0] == "opportunity"]


def test_walking_out_of_two_foes_reach_gives_each_one_strike():
    game, content = fighting()
    found, told = walk(game, content, "L19", random.Random(3))
    assert sorted(strikes(told)) == ["gorp", "nib"]
    assert sorted(game.fight.reacted) == ["gorp", "nib"]
    reached = [event for event in told if event[0] == "reach"]
    assert len(reached) == 2 and all(isinstance(event[1], int) for event in reached)


def test_a_walk_that_stays_beside_the_foe_provokes_nothing():
    game, content = fighting(gorp="Z5")
    found, told = walk(game, content, "L22", random.Random(3))
    assert strikes(told) == [] and game.figures["roman"].cell == parse_cell("L22")


def test_after_disengage_the_walk_provokes_nothing():
    game, content = fighting()
    game.fight.disengaged = ["roman"]
    found, told = walk(game, content, "L19", random.Random(3))
    assert strikes(told) == [] and game.fight.reacted == []


def test_a_hidden_hero_provokes_nothing():
    game, content = fighting()
    game.fight.hidden = ["roman"]
    assert strikes(walk(game, content, "L19", random.Random(3))[1]) == []


def test_a_foe_strikes_once_a_round_its_reaction_comes_back_on_its_own_turn():
    game, content = fighting(gorp="Z5")
    game.fight.reacted = ["nib"]
    assert strikes(walk(game, content, "L19", random.Random(3))[1]) == []
    game.fight.at = game.fight.order.index("nib")
    fight.begin_turn(game)
    assert game.fight.reacted == []


def test_a_hero_who_drops_stops_where_the_foe_struck_and_the_turn_is_spent():
    game, content = fighting(gorp="Z5")
    game.figures["roman"].hp = 1
    (path, cost), told = walk(game, content, "L19", Dice(19, 2))
    roman = game.figures["roman"]
    assert roman.down and roman.cell == path[-1]
    assert distance(roman.cell, game.figures["nib"].cell) == 1
    assert game.fight.action_used and game.fight.bonus_used and game.fight.move_left == 0


def test_an_attack_that_must_close_in_past_a_foe_is_refused_in_words():
    game, content = fighting(gorp="O23")
    before = game.figures["roman"].cell
    why = resolve(game, content, "roman", "gorp", "quarterstaff", random.Random(1))
    assert why == "Walking to Gorp takes Roman out of Nib's reach: walk first, or Disengage."
    assert game.figures["roman"].cell == before and game.fight.reacted == []
