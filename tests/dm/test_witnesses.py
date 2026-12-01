"""Witness tracking on logged lines & solo-scene patience narration:
- Acting alone on an empty road records `seen_by=[]`, triggers narrator-only `ALONE_RULES`, and never hurts NPC
  reputation (`feels` or `cold` mishaps).
- Walking into town (same zone) marks earlier solo lines as unwitnessed and privately-witnessed lines with who
  actually saw them, so uninvolved NPCs do not react to things they never saw.
"""

from dataclasses import replace
from pathlib import Path

from game.content.load import load
from game.dm import prompt_patience
from game.dm.prompt import turn_prompt
from game.rules.grid import parse_cell
from game.state import store
from game.state.model import Seat
from game.table import feelings, mishaps, setup
from game.table.stagehand import Stagehand

ROOT = Path("content")


def _karnholt_stage(cell: str):
    content = load(ROOT, "karnholt-vale", "the-invitation")
    game = setup.new_game(content, "g-witness", "multiplayer")
    game.seats = [Seat(1, "roman", "host", "Roman")]
    setup.begin(game, content)
    game.figures["roman"].cell = parse_cell(cell)
    return Stagehand(game, content)


def test_solo_stunt_on_empty_road_records_no_witnesses_and_uses_alone_patience_rules():
    # X39 is at the bottom of Carrow Pass road, far from Luca (W19) and every village NPC
    stage = _karnholt_stage("X39")
    stage.line("roman", "I take off my boots and do a ridiculous jig in the snow.")
    stage.line("narrator", "Only the wind and the empty snow see it.")
    assert stage.game.log[-2].seen_by == []
    assert stage.game.log[-1].seen_by == []

    # Reputation cannot suffer while alone: cold mishap skips and feelings asks nobody
    assert mishaps._cold(stage, "roman") is None
    assert feelings.asked(stage.game, stage.content, "I shout at Luca and Dorka", stage.events) == []

    # Patience prompt uses ALONE_RULES (narrator only, never "the people here")
    stage.game.patience["roman"] = 2
    stage.game.judged = {"hero": "roman", "score": 2, "mishap": None}
    text = prompt_patience.turn_part(stage.game, stage.content, "roman")
    assert prompt_patience.ALONE_RULES["amused"] in text
    assert prompt_patience.RULES["amused"] not in text


def test_walking_into_town_marks_earlier_solo_lines_as_unwitnessed():
    stage = _karnholt_stage("X39")
    stage.line("roman", "I dance naked on the empty pass road.")
    stage.line("narrator", "The cold wind carries no applause; nobody is there to see it.")

    # Walk north into the village square beside Captain Luca Brandt (W19)
    stage.game.figures["roman"].cell = parse_cell("X30")
    prompt = turn_prompt(stage.game, stage.content, ("roman", "Good evening, Captain."))
    assert "(alone — no NPC saw or heard this:)" in prompt
    assert "never let an NPC react to a line marked alone" in prompt
    assert "I dance naked on the empty pass road." in prompt


def test_privately_witnessed_lines_name_only_the_actual_witnesses():
    stage = _karnholt_stage("AJ12")  # beside Father Emeric (AJ11), far from Luca (X29)
    # the lamps out: by the lych-gate's lamp Henrik is seen across the dark (game/rules/sight.py lit_seen), and this
    # is about a word only Emeric hears (the content is this test's own load)
    zone = stage.content.zones["karnholt"]
    stage.content.zones["karnholt"] = replace(zone, lights=())
    stage.line("roman", "I juggle turnips in front of Father Emeric.")
    stage.line("emeric", "Keep your voice down.")
    assert stage.game.log[-2].seen_by == ["emeric"]

    # Walk over to Captain Luca Brandt (X29: he stays on the pass road where he met the heroes)
    stage.game.figures["roman"].cell = parse_cell("X30")
    stage.line("roman", "Evening, Captain.")
    assert "luca" in stage.game.log[-1].seen_by
    prompt = turn_prompt(stage.game, stage.content, ("roman", "What's the news?"))
    assert "(witnessed only by Father Emeric — others here did not see or hear this:)" in prompt
    assert "(witnessed by those here now:)" in prompt


def test_line_seen_by_round_trips_through_save_and_load(tmp_path):
    stage = _karnholt_stage("X39")
    stage.line("roman", "A secret whispered to the trees.")
    path = tmp_path / "save.json"
    store.save(stage.game, path)
    loaded = store.load(path)
    assert loaded.log[-1].seen_by == []
