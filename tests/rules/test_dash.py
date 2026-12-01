"""The dash (docs/integration.md section 9): on a hero's own turn a walk farther than the movement left, but within
it plus the hero's speed, is allowed while the action is unused, and it spends the action."""

from game.rules import fight
from tests.rules.boards import Dice, cell, content, figure, game, zone

FIELD = ["...................."] * 3


def board():
    roman = figure("roman", "A1", speed=6)
    nib = figure("nib", "T3", side="foe", speed=6)
    g, c = game([roman, nib]), content(zone(FIELD))
    fight.start(g, c, ["nib"], Dice(15, 2))
    assert g.fight.current == "roman"
    return g, c


def test_a_walk_within_the_movement_left_is_no_dash():
    g, c = board()
    path, cost = fight.step(g, c, "roman", "E1")
    assert cost == 4 and g.fight.move_left == 2 and g.fight.action_used is False


def test_a_longer_walk_is_a_dash_that_spends_the_action():
    g, c = board()
    path, cost = fight.step(g, c, "roman", "J1", dash=True)
    assert cost == 9 and g.figures["roman"].cell == cell("J1")
    assert g.fight.action_used is True and g.fight.move_left == 3


def test_a_dash_after_some_movement_counts_what_is_left():
    g, c = board()
    fight.step(g, c, "roman", "E1")
    fight.step(g, c, "roman", "L1", dash=True)
    assert g.fight.action_used is True and g.fight.move_left == 1


def test_a_dash_with_no_movement_left_is_still_allowed():
    g, c = board()
    fight.step(g, c, "roman", "G1")
    assert g.fight.move_left == 0
    fight.step(g, c, "roman", "J1", dash=True)
    assert g.fight.action_used is True and g.fight.move_left == 3


def test_beyond_a_dash_the_walk_is_refused_and_nothing_changes():
    g, c = board()
    assert fight.step(g, c, "roman", "N1", dash=True) == "N1 is out of reach."
    assert g.figures["roman"].cell == cell("A1")
    assert g.fight.action_used is False and g.fight.move_left == 6


def test_no_dash_once_the_action_is_used():
    g, c = board()
    fight.use_action(g)
    assert fight.step(g, c, "roman", "J1", dash=True) == "J1 is out of reach."
    fight.step(g, c, "roman", "G1")
    assert fight.step(g, c, "roman", "H1", dash=True) == "Your movement is spent."


def test_a_creature_never_dashes():
    g, c = board()
    fight.end_turn(g)
    assert g.fight.current == "nib"
    assert fight.step(g, c, "nib", "J3", dash=True) == "J3 is out of reach."


def test_without_the_dash_flag_a_step_never_dashes():
    g, c = board()
    assert fight.step(g, c, "roman", "J1") == "J1 is out of reach."
    assert g.fight.action_used is False
