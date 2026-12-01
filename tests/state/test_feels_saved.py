"""A figure's `feels` (docs/decisions.md section 5): null (no view yet) or 0..4, in the state, the save and the
snapshot; a save from before it loads null."""

import json

from game.state import store
from game.state.view import snapshot
from tests.table.real_world import real_content, real_game

FLOOR = {"open": True, "why": "", "busy": None}


def test_a_new_figure_has_no_view_yet():
    game = real_game()
    assert game.figures["maple"].feels is None and game.figures["roman"].feels is None


def test_feels_is_saved_and_loaded(tmp_path):
    game = real_game()
    game.figures["maple"].feels = 3
    game.figures["mayor"].feels = 0
    store.save(game, tmp_path / "g.json")
    back = store.load(tmp_path / "g.json")
    assert back.figures["maple"].feels == 3 and back.figures["mayor"].feels == 0
    assert back.figures["nib"].feels is None


def test_an_old_save_loads_no_view(tmp_path):
    store.save(real_game(), tmp_path / "g.json")
    data = json.loads((tmp_path / "g.json").read_text())
    for fig in data["figures"].values():
        del fig["feels"]
    (tmp_path / "old.json").write_text(json.dumps(data))
    assert store.load(tmp_path / "old.json").figures["maple"].feels is None


def test_the_snapshot_carries_feels_on_every_figure():
    game = real_game()
    game.figures["nib"].feels = 1
    figures = {f["id"]: f for f in snapshot(game, real_content(), FLOOR, ())["figures"]}
    assert figures["nib"]["feels"] == 1
    assert figures["roman"]["feels"] is None
