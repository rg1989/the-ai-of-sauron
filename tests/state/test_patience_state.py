"""The DM's patience in the state and the snapshot (docs/notes/patience-design.md sections 2 and 5): the counts, the
mishaps had and the jinx are saved; an old save loads with every player calm; each seat in the snapshot carries its
player's mood (never the count) and the rolls its hero still makes at a disadvantage."""

import json

from game.state import store
from game.state.view import snapshot
from tests.table.real_world import real_content, real_game

FLOOR = {"open": True, "why": "", "busy": None}


def test_the_patience_is_saved_and_loaded(tmp_path):
    game = real_game()
    game.patience = {"roman": 7}
    game.mishaps = {"roman": 2}
    game.jinxed = {"roman": 3}
    game.judged = {"hero": "roman", "score": 2, "mishap": "jinx"}
    store.save(game, tmp_path / "g.json")
    back = store.load(tmp_path / "g.json")
    assert back.patience == {"roman": 7} and back.mishaps == {"roman": 2} and back.jinxed == {"roman": 3}
    assert back.judged == {"hero": "roman", "score": 2, "mishap": "jinx"}


def test_an_old_save_loads_with_every_player_calm(tmp_path):
    store.save(real_game(), tmp_path / "g.json")
    data = json.loads((tmp_path / "g.json").read_text())
    for key in ("patience", "mishaps", "jinxed", "judged"):
        del data[key]
    (tmp_path / "old.json").write_text(json.dumps(data))
    old = store.load(tmp_path / "old.json")
    assert old.patience == {} and old.mishaps == {} and old.jinxed == {} and old.judged is None
    shown = snapshot(old, real_content(), FLOOR, ())
    assert [seat["mood"] for seat in shown["seats"]] == ["calm", "calm"]


def test_each_seat_shows_its_players_mood_and_jinx_and_never_the_count():
    game = real_game()
    game.patience = {"roman": 4}
    game.jinxed = {"roman": 2}
    seats = snapshot(game, real_content(), FLOOR, ())["seats"]
    roman, nina = seats
    assert roman["mood"] == "irritated" and roman["jinx"] == 2
    assert nina["mood"] == "calm" and nina["jinx"] == 0
    assert "patience" not in json.dumps(seats) and "4" not in json.dumps(roman["mood"])
