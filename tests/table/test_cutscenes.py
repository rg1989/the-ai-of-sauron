"""Cutscenes on the board (docs/integration.md section 4, play_cutscene): on, stage walks, the fixed lines, the
DM's beat, the after walks, off, played. The great sneeze at Begin; the toll gate on arrival in the Underburrow."""

import pytest

from game.content.model import Cutscene
from game.rules.grid import distance, parse_cell
from game.table.cutscenes import beat_ask
from tests.table.real_world import real_content, real_game
from tests.table.tables import HOST, Echo, Screens, close, make_table


@pytest.fixture
def screens(tmp_path):
    table = make_table(tmp_path, brain=Echo())
    yield Screens(table)
    close(table)


def kinds(beats) -> list[str]:
    return [b.get("cue") or b["kind"] for b in beats if b["kind"] != "state"]


def test_begin_plays_the_prologue_the_opening_and_the_great_sneeze_in_the_tower(screens):
    screens.lobby()
    beats = screens.beats["host"]
    said = [(b["by"], b["text"]) for b in beats if b["kind"] == "line"]
    act = real_content().act
    assert said[0] == ("narrator", act.prologue) and said[1] == ("narrator", act.opening)
    assert [by for by, _ in said[2:5]] == ["professor", "folio", "professor"]
    # the opening inside its own cutscene (act `intro`: a still for the prologue, one for the opening), then the scene
    assert kinds(beats)[:5] == ["cutscene", "line", "cutscene", "line", "cutscene"]
    assert kinds(beats)[5:] == ["cutscene", "line", "line", "line", "line", "cutscene"]
    on = next(b for b in beats if b["kind"] == "cutscene" and b["on"] and b["id"] != "intro")
    assert on["id"] == "great-sneeze" and on["backdrop"].startswith("/art/cutscenes/")
    assert screens.table.game.played == ["great-sneeze"] and screens.table.game.cutscene is None


def test_the_great_sneeze_speakers_stand_in_the_tower_with_the_heroes(screens):
    screens.lobby()
    line = next(b for b in screens.beats["host"] if b["kind"] == "line" and b["by"] == "professor")
    here = {f["id"] for f in line["state"]["figures"]}
    assert {"professor", "folio", "roman", "nina"} <= here
    assert line["state"]["cutscene"] == "great-sneeze"


def test_the_dm_is_told_the_lines_word_for_word_and_asked_for_the_beat(screens):
    screens.lobby()
    asks = [user for _, user in screens.table.brain.calls]
    assert any("I sneezed out my entire contents!" in user and "Do not repeat them" in user for user in asks)


def test_the_toll_gate_kobolds_meet_the_party_at_the_ladder_and_walk_back_after(tmp_path):
    table = make_table(tmp_path, brain=Echo())
    try:
        screens = Screens(table)
        table.game = real_game({"roman": "J24", "nina": "I23"})
        table.game.figures["nib"].zone = "underburrow"
        table.game.figures["gorp"].zone = "underburrow"
        table.game.figures["gorp"].cell = (40, 40)
        table.game.figures["nib"].cell = (41, 40)
        screens.do("host", "travel", seat=1, exit=[9, 25])
        beats = screens.beats["host"]
        lines = [b for b in beats if b["kind"] == "line" and b["by"] in ("snikk", "fizzwick", "nubbin")]
        assert [b["by"] for b in lines] == ["snikk", "fizzwick", "nubbin"]
        for line in lines:
            figures = {f["id"]: f for f in line["state"]["figures"]}
            assert {"roman", "nina", "folio", "snikk", "fizzwick", "nubbin"} <= set(figures)
            roman = figures["roman"]["cell"]
            assert all(distance(figures[k]["cell"], roman) <= 8 for k in ("snikk", "fizzwick", "nubbin"))
        game = table.game
        assert game.played == ["toll-gate"]
        assert game.figures["snikk"].cell == parse_cell("V20")
        assert game.figures["nubbin"].cell == parse_cell("T23")
    finally:
        close(table)


def test_a_cutscene_walk_that_cannot_be_made_is_skipped(tmp_path):
    table = make_table(tmp_path, brain=Echo())
    try:
        table.game = real_game()
        table.subscribe(HOST)
        scene = Cutscene(
            id="test",
            title="A Test",
            when={},
            backdrop="art/x.jpg",
            lines=({"by": "nib", "mood": "", "text": "Hello!"},),
            stage=({"who": "nib", "cell": (0, 0)},),
        )
        from game.table import cutscenes
        from game.table.director import Work

        work = Work(table, table.generation)
        cutscenes.play(work, scene)
        assert [b["kind"] for b in work.beats if b["kind"] in ("cutscene", "line")] == ["cutscene", "line", "cutscene"]
        assert table.game.played == ["test"]
    finally:
        close(table)


def test_beat_ask_names_the_speakers_and_drops_the_sound_tags():
    content = real_content()
    scene = next(s for s in content.act.cutscenes if s.id == "great-sneeze")
    ask = beat_ask(real_game(), scene)
    assert "Professor Barnaby Quillfeather: Crumbs! I am allergic" in ask
    assert "<short pause>" not in ask and "end on a choice" in ask
