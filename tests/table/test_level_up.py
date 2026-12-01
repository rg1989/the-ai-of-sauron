"""A level-up at the table (docs/heroes.md sections 3 and 4): when the act's milestone is reached the heroes go up
one level each, a level_up cue apiece (`who`, `level`, `gains`, `picks`); picks wait on the sheet (`pending`) until
POST /api/level {seat, picks} answers them all at once, with no DM call; then the next level when it is due."""

import pytest

from game.table import stage_level
from game.table.errors import Refused
from tests.rules.test_levels import with_spells
from tests.table.real_world import real_game, real_stage
from tests.table.tables import HOST, Echo, close, make_table

P2 = type(HOST)("p2", "")


@pytest.fixture
def table(tmp_path):
    made = make_table(tmp_path, brain=Echo())
    made.game = real_game({"dottie-ironmuffin": "T22", "nina": "J23"})
    made.game.figures["nib"].cell = (40, 30)
    made.game.figures["gorp"].cell = (42, 30)
    made.subscribe(HOST)
    made.subscribe(P2)
    yield made
    close(made)


def level_cues(table) -> list[dict]:
    return [b for b in table.beats.log() if b.get("cue") == "level_up"]


def test_the_pie_thieves_page_home_levels_every_hero_after_the_job_settles(table):
    table.game.pages = ["kobold"]
    table.command(HOST, "say", {"seat": 1, "text": "We look around the lane."})
    assert table.idle(10)
    cues = level_cues(table)
    assert [(c["who"], c["level"], c["picks"]) for c in cues] == [("dottie-ironmuffin", 2, False), ("nina", 2, True)]
    assert cues[0]["gains"][0] == "Level 2"
    dottie = next(f for f in cues[0]["state"]["figures"] if f["id"] == "dottie-ironmuffin")
    assert dottie["sheet"]["level"] == 2 and dottie["max_hp"] == 13 + 9 and dottie["hp"] == dottie["max_hp"]
    nina = next(f for f in cues[0]["state"]["figures"] if f["id"] == "nina")
    assert nina["sheet"]["level"] == 1  # Nina's own cue comes after Dottie's
    assert table.game.sheets["nina"]["pending"]["picks"][0]["id"] == "expertise"


def test_the_level_command_answers_the_picks_with_no_dm_call(table):
    table.game.pages = ["kobold"]
    table.command(HOST, "say", {"seat": 1, "text": "We look around the lane."})
    assert table.idle(10)
    for player in (HOST, P2):  # both screens played the answer: the floor opens
        table.command(player, "heard", {"seq": table.beats.last_seq()})
    with pytest.raises(Refused, match="choose 2 different"):
        table.command(P2, "level", {"seat": 2, "picks": {"expertise": ["insight"]}})
    answers = with_spells(table.game.sheets["nina"], {"expertise": ["insight", "persuasion"]})
    table.command(P2, "level", {"seat": 2, "picks": answers})
    assert not table.director.busy()
    nina = table.game.sheets["nina"]
    assert nina["pending"] is None and nina["expertise"] == ["insight", "persuasion"]
    picked = next(b for b in table.beats.log() if b.get("what") == "level_picks")
    shown = next(f for f in picked["state"]["figures"] if f["id"] == "nina")
    assert shown["sheet"]["pending"] is None
    assert next(s for s in shown["sheet"]["skills"] if s["id"] == "insight")["trained"] == "expertise"


def test_with_picks_waiting_a_hero_levels_no_further_and_goes_on_once_they_are_made():
    stage = real_stage(heroes={"nina": "J23", "roman": "L23"})
    stage.game.pages = ["a", "b", "c", "d", "e"]
    assert stage_level.level_ups(stage) == 2
    assert stage_level.level_ups(stage) == 0  # both wait for their level-2 picks
    stage.take()
    stage_level.answer(stage, "nina", with_spells(stage.game.sheets["nina"], {"expertise": ["insight", "persuasion"]}))
    events = stage.take()
    assert [e.get("what") or e.get("cue") for e in events] == ["level_picks", "level_up"]
    assert events[1]["level"] == 3 and stage.game.sheets["nina"]["subclass"] == "college-of-lore"


def test_no_level_up_in_a_fight():
    stage = real_stage()
    stage.game.pages = ["kobold"]
    stage.start_fight(["nib", "gorp"])
    assert stage_level.level_ups(stage) == 0
    with pytest.raises(Refused, match="Not in a fight"):
        stage_level.answer(stage, "nina", {})
