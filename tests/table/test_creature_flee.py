"""A creature's flee has one route: the one its tactics planned is the one the board plays (review finding 13).

Real content: Nib and Gorp flee to J24 when alone, dive into the old well (J26) and stand in the Underburrow.
"""

from game.rules import tactics
from game.rules.grid import parse_cell
from game.state.model import Fight
from game.table import creatures
from game.table.stagehand import Stagehand
from tests.rules.boards import Dice
from tests.table.real_world import real_content, real_game


class Job:
    """The part of a director Work that creatures.turn uses."""

    def __init__(self, game):
        self.content = real_content()
        self.stage = Stagehand(game, self.content, Dice(10))

    @property
    def game(self):
        return self.stage.game


def far_nib_alone():
    game = real_game()
    game.figures["gorp"].status = "caught"
    game.figures["nib"].cell = parse_cell("O23")
    game.fight = Fight(order=["nib", "roman", "nina"], move_left=6)
    return game


def test_the_flee_played_is_the_route_the_tactics_planned(monkeypatch):
    job = Job(far_nib_alone())
    [planned] = tactics.plan(job.game, job.content, "nib")
    assert planned[0] == "flee" and len(planned[1]) > 2
    short = ("flee", planned[1][:2], planned[2])
    monkeypatch.setattr(tactics, "plan", lambda game, content, cid: [short])
    creatures.turn(job, "nib")
    [walk] = [e for e in job.stage.take() if e.get("cue") == "walk"]
    assert walk["who"] == "nib" and walk["path"] == [list(c) for c in short[1]]
    assert job.game.figures["nib"].cell == tuple(short[1][-1])


def test_a_planned_flee_that_reaches_the_well_leaves_the_zone():
    game = far_nib_alone()
    game.figures["nib"].cell = parse_cell("K23")
    job = Job(game)
    creatures.turn(job, "nib")
    [flee] = [e for e in job.stage.take() if e.get("cue") == "flee"]
    assert flee["exit"] == [9, 25]
    assert job.game.figures["nib"].zone == "underburrow"


def test_a_flee_rule_works_only_in_its_own_zone():
    """fix-1 s1: Gorp, alone in the Underburrow, ran for "the well" by Thimblewick's squares, out of sight."""
    game = real_game({"roman": "F9", "nina": "F10"}, zone="underburrow")
    game.figures["nib"].status = "caught"
    gorp = game.figures["gorp"]
    gorp.zone, gorp.cell = "underburrow", parse_cell("G9")
    game.fight = Fight(order=["gorp", "roman", "nina"], move_left=6)
    [step] = tactics.plan(game, real_content(), "gorp")
    assert step[0] == "attack"
