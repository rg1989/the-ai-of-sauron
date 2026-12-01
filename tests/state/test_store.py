import json

import pytest

from game.state import store
from game.state.model import Attack, Fight, Figure, Game, GroundItem, Held, Line, Seat


def full_game() -> Game:
    nib = Figure(
        id="nib",
        name="Nib",
        kind="kobold",
        model="runaway-bestiary/nib",
        zone="thimblewick",
        cell=(10, 22),
        side="foe",
        hp=5,
        max_hp=5,
        ac=12,
        speed=6,
        init=2,
        attacks=[Attack(id="claws", name="claws", to_hit=4, damage="1d4+2")],
        holds={"right": Held("pie", "pie-berry"), "left": Held("pie")},
        group="pie-thieves",
    )
    roman = Figure(
        id="roman",
        name="Roman",
        kind="hero",
        model="heroes/roman",
        zone="thimblewick",
        cell=(9, 10),
        side="hero",
        hp=8,
        max_hp=8,
        ac=11,
        speed=7,
        checks={"arcana": 5, "dex save": 1},
        wears={"head": Held("pointed-hat")},
        seat=1,
    )
    return Game(
        id="g-20261114-1530",
        world="dappled-downs",
        act="runaway-bestiary",
        zone="thimblewick",
        phase="play",
        v=12,
        seq=40,
        host="host",
        zones_open=["thimblewick", "underburrow"],
        seats=[Seat(id=1, hero="roman", owner="host", owner_name="Roman")],
        figures={"nib": nib, "roman": roman},
        ground=[GroundItem(id="g1", item="pie", zone="thimblewick", cell=(11, 23), skin="pie-berry")],
        fight=Fight(order=["roman", "nib"], round=2, at=1, move_left=3, inits={"roman": 15, "nib": 9}),
        pages=["kobold"],
        quests={"pie-panic": "open"},
        noticed=["pie-thieves"],
        doors_open=[(8, 14), (9, 14)],
        ground_made=1,
        log=[Line(seq=39, by="nib", name="Nib", text="Unhand that crust!")],
    )


def test_a_saved_game_loads_back_the_same(tmp_path):
    game = full_game()
    where = tmp_path / "saves" / "g.json"
    store.save(game, where)
    back = store.load(where)
    assert back == game
    assert back.figures["nib"].cell == (10, 22)
    assert isinstance(back.figures["nib"].holds["right"], Held)
    assert isinstance(back.fight, Fight) and back.fight.current == "nib"
    assert back.doors_open == [(8, 14), (9, 14)]
    assert isinstance(back.ground[0].cell, tuple)


def test_the_file_is_plain_json(tmp_path):
    where = tmp_path / "g.json"
    store.save(full_game(), where)
    data = json.loads(where.read_text())
    assert data["figures"]["nib"]["cell"] == [10, 22]
    assert data["fight"]["order"] == ["roman", "nib"]


def test_a_game_without_a_fight_loads(tmp_path):
    game = full_game()
    game.fight = None
    store.save(game, tmp_path / "g.json")
    assert store.load(tmp_path / "g.json").fight is None


def test_a_failed_save_leaves_the_old_file_whole(tmp_path, monkeypatch):
    where = tmp_path / "g.json"
    store.save(full_game(), where)
    before = where.read_text()

    def broken(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(store.json, "dump", broken)
    changed = full_game()
    changed.v = 99
    with pytest.raises(OSError):
        store.save(changed, where)
    assert where.read_text() == before
    assert [p.name for p in tmp_path.iterdir()] == ["g.json"]
