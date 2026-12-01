"""The difficulty in the state (docs/SPEC.md section 5a): saved with the game; a save made before the setting
loads as "story" (the owner's games so far were tuned to it); the snapshot carries the "difficulty" block, and a
figure's "ac" is the AC a hero's roll must reach now."""

import json

from game.state import store
from game.state.view import snapshot
from tests.rules.boards import content, figure, game, zone
from tests.state.test_store import full_game

FLOOR = {"open": True, "why": "", "busy": None}


def test_a_save_with_a_level_keeps_it(tmp_path):
    g = full_game()
    g.difficulty = "hard"
    store.save(g, tmp_path / "g.json")
    assert store.load(tmp_path / "g.json").difficulty == "hard"


def saved_before_the_setting(tmp_path, phase: str):
    """A save as the game wrote it before the difficulty existed: no "difficulty" field."""
    where = tmp_path / "g.json"
    game = full_game()
    game.phase = phase
    store.save(game, where)
    data = json.loads(where.read_text(encoding="utf-8"))
    del data["difficulty"]
    where.write_text(json.dumps(data), encoding="utf-8")
    return where


def test_a_lobby_saved_without_the_field_loads_as_story(tmp_path):
    assert store.load(saved_before_the_setting(tmp_path, "lobby")).difficulty == "story"


def test_a_game_in_play_saved_without_the_field_keeps_the_numbers_it_began_with(tmp_path):
    """Its figures carry the numbers it began with (since 2026-11-15 18:55 the thieves' AC 7, claws -3): at "story"
    they would be eased twice (AC 2, claws -8). It loads at "standard", so every roll is what it was."""
    back = store.load(saved_before_the_setting(tmp_path, "play"))
    assert back.difficulty == "standard"


def test_the_models_own_default_is_the_numbers_as_written():
    assert full_game().difficulty == "standard"


def board(level: str):
    g = game([figure("roman", "A1"), figure("folio", "B1", side="friend"), figure("nib", "C1", side="foe")])
    g.difficulty = level
    return g, content(zone(["....."]))


def shown(snap: dict, fid: str) -> dict:
    return next(f for f in snap["figures"] if f["id"] == fid)


def test_the_snapshot_has_the_difficulty_block():
    g, c = board("easy")
    snap = snapshot(g, c, FLOOR, set())
    assert snap["difficulty"]["level"] == "easy"
    assert [lv["id"] for lv in snap["difficulty"]["levels"]] == ["story", "easy", "standard", "hard"]
    assert snap["difficulty"]["levels"][3] == {
        "id": "hard",
        "name": "Hard",
        "about": "Foes are harder to hit and hit more often.",
    }


def test_a_foes_ac_in_the_snapshot_is_after_the_level_and_nobody_elses_moves():
    g, c = board("story")
    snap = snapshot(g, c, FLOOR, set())
    assert shown(snap, "nib")["ac"] == 7
    assert shown(snap, "roman")["ac"] == 12 and shown(snap, "folio")["ac"] == 12
    g.difficulty = "hard"
    assert shown(snapshot(g, c, FLOOR, set()), "nib")["ac"] == 14
