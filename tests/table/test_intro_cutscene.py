"""The opening as a cutscene (owner, 2026-11-22: "the game begins from narration while I look at a dark road; it
should be cinematic"): an act's `intro` names a still for its prologue and one for its opening; the two narrator
lines play inside a cutscene that shows the first still and turns to the second (game/table/jobs.py open_game)."""

from game.content.load import load
from tests.table.real_world import ROOT
from tests.table.tables import Screens, close, make_table


def test_both_campaigns_name_their_opening_stills():
    for act in ("the-invitation", "runaway-bestiary"):
        intro = load(ROOT, act=act).act.intro
        assert intro["prologue"].startswith("art/cutscenes/") and intro["opening"].startswith("art/cutscenes/")


def test_the_prologue_and_the_opening_play_inside_a_cutscene_with_their_stills(tmp_path):
    table = make_table(tmp_path, mode="solo")
    try:
        screens = Screens(table)
        screens.do("host", "claim", hero="roman")
        screens.do("host", "begin")
        beats = screens.beats["host"]
        kinds = [(b["kind"], b.get("on"), b.get("backdrop"), b.get("by")) for b in beats]
        first = kinds.index(("cutscene", True, "/art/cutscenes/runaway-bestiary/intro-prologue.jpg", None))
        prologue = kinds.index(("line", None, None, "narrator"), first)
        turn = kinds.index(("cutscene", True, "/art/cutscenes/runaway-bestiary/intro-opening.jpg", None), prologue)
        assert ("line", None, None, "narrator") in kinds[turn:]
    finally:
        close(table)
