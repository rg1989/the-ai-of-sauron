"""The mature setting in the state and the snapshot (docs/notes/mature.md): the heat level, who agreed, the bonds and
an open interlude are saved; an act with no rating has no `mature` block in its snapshot (null) and its music is as
before; a mature act's block carries the notice, the agreement, the level, who agreed, the bonds and the interlude,
whose music is the romance theme."""

import json

from game.content.mature import AGREEMENT, NOTICE
from game.state import romance, store
from game.state.view import snapshot
from tests.table.mature_act import mature_content
from tests.table.real_world import real_content, real_game

FLOOR = {"open": True, "why": "", "busy": None}


def test_a_new_game_is_veiled_with_nobody_agreed_and_no_bond():
    game = real_game()
    assert game.heat == "veiled" and game.agreed == [] and game.bonds == {} and game.interlude is None
    assert romance.bond_of(game, "roman", "maple") == "stranger"


def test_the_mature_state_is_saved_and_loaded(tmp_path):
    game = real_game()
    game.heat = "explicit"
    game.agreed = ["host", "p2"]
    romance.set_bond(game, "roman", "maple", "close")
    game.interlude = {"hero": "roman", "with": ["maple"], "card": "interlude-inn-room"}
    store.save(game, tmp_path / "g.json")
    back = store.load(tmp_path / "g.json")
    assert back.heat == "explicit" and back.agreed == ["host", "p2"]
    assert romance.bond_of(back, "roman", "maple") == "close"
    assert back.interlude == {"hero": "roman", "with": ["maple"], "card": "interlude-inn-room"}


def test_an_old_save_loads_veiled_with_no_bond(tmp_path):
    store.save(real_game(), tmp_path / "g.json")
    data = json.loads((tmp_path / "g.json").read_text())
    for key in ("heat", "agreed", "bonds", "interlude"):
        del data[key]
    (tmp_path / "old.json").write_text(json.dumps(data))
    old = store.load(tmp_path / "old.json")
    assert old.heat == "veiled" and old.agreed == [] and old.bonds == {} and old.interlude is None


def test_a_bond_back_to_stranger_is_forgotten():
    game = real_game()
    romance.set_bond(game, "roman", "maple", "warm")
    romance.set_bond(game, "nina", "maple", "lover")
    romance.set_bond(game, "roman", "maple", "stranger")
    assert game.bonds == {"maple": {"nina": "lover"}}
    assert romance.bonds_of(game, "maple") == {"nina": "lover"}


def test_a_plain_act_has_no_mature_block_and_its_music_as_before():
    game = real_game()
    game.interlude = {"hero": "roman", "with": ["maple"], "card": "x"}  # never in a plain act; the music ignores it
    shown = snapshot(game, real_content(), FLOOR, ())
    assert shown["mature"] is None and shown["music_scene"] is None


def test_a_mature_act_s_block():
    game = real_game()
    game.agreed = ["host"]
    romance.set_bond(game, "roman", "maple", "warm")
    block = snapshot(game, mature_content(), FLOOR, ())["mature"]
    assert block == {
        "rating": "mature",
        "notice": NOTICE,
        "agreement": AGREEMENT,
        "heat": "veiled",
        "heats": [
            {"id": "veiled", "name": "Veiled", "about": romance.HEATS[0].about},
            {"id": "explicit", "name": "Explicit", "about": romance.HEATS[1].about},
        ],
        "agreed": ["host"],
        "bonds": {"maple": {"roman": "warm"}},
        "interlude": None,
    }


def test_an_open_interlude_shows_its_card_and_plays_the_romance_theme():
    game = real_game()
    game.interlude = {"hero": "roman", "with": ["maple"], "card": "interlude-inn-room"}
    shown = snapshot(game, mature_content(), FLOOR, ())
    assert shown["mature"]["interlude"] == {
        "hero": "roman",
        "with": ["maple"],
        "card": "/art/cutscenes/runaway-bestiary/interlude-inn-room.jpg",
    }
    assert shown["music_scene"] == {"place": "themes", "mood": "romance"}


def test_the_menu_has_no_mature_block():
    game = real_game()
    game.phase = "menu"
    assert snapshot(game, mature_content(), FLOOR, ())["mature"] is None
