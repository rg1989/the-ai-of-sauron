"""The menu and the mode in the state (docs/SPEC.md section 5b): `phase` is menu, lobby or play; `Game.mode` is solo or
multiplayer. A save made before the mode existed loads as multiplayer (anyone took a hero then). A menu game has no
world, act, zone or figures, and its snapshot shows none."""

import json

from game.state import store
from game.state.model import Game
from game.state.view import snapshot
from tests.rules.boards import content, zone
from tests.state.test_store import full_game

FLOOR = {"open": True, "why": "", "busy": None}


def test_a_game_is_multiplayer_unless_it_says_solo():
    assert Game(id="g", world="w", act="a", zone="z").mode == "multiplayer"


def test_the_mode_is_saved_with_the_game(tmp_path):
    g = full_game()
    g.mode = "solo"
    store.save(g, tmp_path / "g.json")
    assert store.load(tmp_path / "g.json").mode == "solo"


def test_a_save_from_before_the_mode_loads_as_multiplayer(tmp_path):
    where = tmp_path / "g.json"
    store.save(full_game(), where)
    data = json.loads(where.read_text(encoding="utf-8"))
    del data["mode"]
    where.write_text(json.dumps(data), encoding="utf-8")
    assert store.load(where).mode == "multiplayer"


def test_a_menu_game_is_saved_and_loaded_with_its_level(tmp_path):
    menu = Game(id="", world="", act="", zone="", phase="menu", v=40, seq=12, difficulty="hard")
    store.save(menu, tmp_path / "g.json")
    back = store.load(tmp_path / "g.json")
    assert (back.phase, back.difficulty, back.v, back.seq) == ("menu", "hard", 40, 12)


def test_the_snapshot_of_a_menu_shows_no_figures_no_ground_and_no_mode():
    menu = Game(id="", world="", act="", zone="", phase="menu")
    shown = snapshot(menu, content(zone(["...."], zone_id="thimblewick")), FLOOR, [])
    assert shown["phase"] == "menu" and shown["figures"] == [] and shown["ground"] == []
    assert shown["mode"] is None and shown["map"]["fog"] is None


def test_the_snapshot_of_a_lobby_or_a_game_says_its_mode():
    g = full_game()
    g.mode = "solo"
    shown = snapshot(g, content(zone(["...."], zone_id=g.zone)), FLOOR, [])
    assert shown["mode"] == "solo"
