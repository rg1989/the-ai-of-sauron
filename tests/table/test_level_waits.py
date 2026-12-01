"""A hint that a level waits (final play: level 3 came only after each player made the level-2 choices, and nothing
on the screen said so). When a hero's next level is due and held back by choices not made, the hero's sheet in the
snapshot says so (`waiting`), and that player's screen shows it as a calm note (web/js/ui/heroes/level-wait.js)."""

from game.rules import levels
from game.state.sheet_view import sheet_block
from game.table import stage_level
from tests.rules.test_levels import with_spells
from tests.table.real_world import real_stage


def five_pages():
    stage = real_stage(heroes={"nina": "J23", "roman": "L23"})
    stage.game.pages = ["a", "b", "c", "d", "e"]  # the milestone gives level 3
    stage_level.level_ups(stage)  # level 2 for both; Nina's picks wait
    return stage


def test_a_level_held_back_by_choices_is_waiting():
    stage = five_pages()
    sheet = stage.game.sheets["nina"]
    assert sheet["level"] == 2 and sheet["pending"]
    assert levels.waiting(stage.game, stage.content, sheet) == "Level 3 is waiting: make your level 2 choices first"
    block = sheet_block(stage.game, stage.content, stage.game.figures["nina"])
    assert block["waiting"] == "Level 3 is waiting: make your level 2 choices first"


def test_no_hint_when_nothing_waits():
    stage = real_stage(heroes={"nina": "J23", "roman": "L23"})
    stage.game.pages = ["kobold"]  # level 2 only
    stage_level.level_ups(stage)
    sheet = stage.game.sheets["nina"]
    assert sheet["pending"] and levels.waiting(stage.game, stage.content, sheet) is None  # picks, but no level due
    block = sheet_block(stage.game, stage.content, stage.game.figures["nina"])
    assert block["waiting"] is None


def test_the_hint_goes_once_the_choices_are_made():
    stage = five_pages()
    stage_level.answer(stage, "nina", with_spells(stage.game.sheets["nina"], {"expertise": ["insight", "persuasion"]}))
    sheet = stage.game.sheets["nina"]
    assert sheet["level"] == 3
    assert levels.waiting(stage.game, stage.content, sheet) is None
