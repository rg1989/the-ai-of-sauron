"""Game.bested_by (the foes that beat the party in their last fight) is saved and loaded with the game; a save
written before the field existed still loads, with nobody on the record."""

import json

from game.state import store
from tests.state.test_store import full_game


def test_the_record_of_who_beat_the_party_is_saved_and_loaded(tmp_path):
    game = full_game()
    game.bested_by = ["nib", "gorp"]
    where = tmp_path / "g.json"
    store.save(game, where)
    assert json.loads(where.read_text())["bested_by"] == ["nib", "gorp"]
    assert store.load(where).bested_by == ["nib", "gorp"]


def test_a_save_from_before_the_record_loads_with_nobody_on_it(tmp_path):
    where = tmp_path / "old.json"
    store.save(full_game(), where)
    data = json.loads(where.read_text())
    data.pop("bested_by", None)
    where.write_text(json.dumps(data))
    back = store.load(where)
    assert back.bested_by == []
    assert back.figures["nib"].cell == (10, 22)
