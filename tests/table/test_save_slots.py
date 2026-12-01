"""Saved games kept apart, per character (owner, 2026-11-22: "starting a new adventure without destroying the
previous one", "saved under each character", names "the campaign - the zone - date and time", newest first).
game/table/slots.py and the commands save, saves, load, hero_name."""

import json
import time

import pytest

from game.table import slots
from game.table.errors import Refused
from tests.table.tables import GUEST, HOST, close, make_table

STORY = "runaway-bestiary"


@pytest.fixture
def table(tmp_path):
    made = make_table(tmp_path, mode="solo")
    yield made
    close(made)


def begin_as(table, hero: str, name: str = "") -> None:
    table.subscribe(HOST)  # the host's screen is open: Begin waits for every owner to be online
    seat = table.command(HOST, "claim", {"hero": hero})["seat"]
    if name:
        table.command(HOST, "hero_name", {"seat": seat, "name": name})
    table.command(HOST, "begin", {})
    assert table.idle(30)


def test_a_save_is_named_by_story_zone_and_time_and_kept_under_its_character(table):
    begin_as(table, "roman")
    saved = table.command(HOST, "save", {})["slot"]
    assert saved["name"].startswith("The Runaway Bestiary - Thimblewick - ")
    assert saved["characters"] == ["Roman"]
    assert saved["heroes"] == ["roman"] and saved["act"] == "runaway-bestiary"  # the Load screen's picture and face
    groups = table.command(HOST, "saves", {})["groups"]
    assert [g["character"] for g in groups] == ["Roman"]
    assert [s["id"] for s in groups[0]["saves"]] == [saved["id"]]


def test_the_groups_and_their_saves_are_newest_first(tmp_path):
    root = tmp_path / "saves"
    for n, (who, at) in enumerate([("Ann", 100), ("Bo", 200), ("Ann", 300)]):
        path = root / slots.FOLDER / f"s{n}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        meta = {"id": f"s{n}", "name": f"save {n}", "characters": [who], "saved_at": at}
        path.write_text(json.dumps({"meta": meta, "game": {}}))
    groups = slots.listing(root)
    assert [g["character"] for g in groups] == ["Ann", "Bo"]
    assert [s["id"] for s in groups[0]["saves"]] == ["s2", "s0"]


def test_a_new_adventure_over_a_game_in_play_keeps_the_old_game_as_a_save(table):
    begin_as(table, "roman")
    old = table.game.id
    table.command(HOST, "new", {"campaign": STORY, "mode": "solo"})
    groups = table.command(HOST, "saves", {})["groups"]
    assert groups[0]["character"] == "Roman"
    loaded = slots.read(table.saves, groups[0]["saves"][0]["id"])
    assert loaded.id == old and loaded.phase == "play"


def test_load_brings_the_saved_game_back_into_play_for_the_host(table):
    begin_as(table, "roman")
    table.game.figures["roman"].cell = (3, 3)
    slot = table.command(HOST, "save", {})["slot"]["id"]
    table.game.figures["roman"].cell = (9, 9)
    table.command(HOST, "new", {"campaign": STORY, "mode": "solo"})
    assert table.game.phase == "lobby"
    table.command(HOST, "load", {"slot": slot})
    assert table.game.phase == "play"
    assert table.game.figures["roman"].cell == (3, 3)
    assert all(seat.owner == HOST.id for seat in table.game.seats)


def test_two_characters_of_one_hero_have_their_own_saves(table):
    begin_as(table, "roman", "Ivo the Bold")
    assert table.game.figures["roman"].name == "Ivo the Bold"
    table.command(HOST, "save", {})
    time.sleep(0.01)  # the newer save is the newer by its time
    table.command(HOST, "new", {"campaign": STORY, "mode": "solo"})
    begin_as(table, "roman", "Mira")
    table.command(HOST, "save", {})
    groups = table.command(HOST, "saves", {})["groups"]
    assert [g["character"] for g in groups] == ["Mira", "Ivo the Bold"]


def test_only_the_host_saves_or_loads_and_only_a_game_in_play_is_saved(table):
    with pytest.raises(Refused):
        table.command(HOST, "save", {})  # the lobby: nothing to save yet
    begin_as(table, "roman")
    table.subscribe(GUEST)
    for kind, args in (("save", {}), ("load", {"slot": "x"})):
        with pytest.raises(Refused) as refused:
            table.command(GUEST, kind, args)
        assert refused.value.status == 403
    with pytest.raises(Refused) as missing:
        table.command(HOST, "load", {"slot": "../../etc"})
    assert missing.value.status == 400


def test_the_page_may_send_the_save_commands():
    """A command the table knows but the server does not let through never reaches it (a missed hero_name, play 1)."""
    from game.server.http import COMMANDS

    assert {"save", "saves", "load", "hero_name"} <= COMMANDS


def test_save_and_load_work_while_the_game_menu_pauses_the_table(table):
    """Save and Load are in the game menu, and the open menu pauses the table (play 1: Save was refused)."""
    begin_as(table, "roman")
    table.command(HOST, "pause", {"on": True})
    slot = table.command(HOST, "save", {})["slot"]["id"]
    assert table.command(HOST, "saves", {})["groups"]
    table.command(HOST, "load", {"slot": slot})
    assert table.game.phase == "play"


def test_a_server_start_loads_no_game_and_keeps_the_one_left_in_play_as_a_save(tmp_path):
    """Owner, 2026-11-22: after a restart the title offered to end "the game in play"; a start from nothing loads
    no game. The game left in play is not lost: it is a save under its characters."""
    from game.table.table import Table

    first = make_table(tmp_path, mode="solo")
    begin_as(first, "roman")
    first.save()
    close(first)
    again = Table(first.contents, first.brain, first.speaker, first.saves, ticker=False, resume=False)
    try:
        assert again.game.phase == "menu"
        groups = slots.listing(again.saves)
        assert groups[0]["character"] == "Roman"
    finally:
        again.stop()
    third = Table(first.contents, first.brain, first.speaker, first.saves, ticker=False, resume=False)
    third.stop()
    assert len(slots.listing(first.saves)[0]["saves"]) == 1, "a second start keeps no second copy"


def test_after_a_restart_the_title_offers_the_game_that_was_in_play(tmp_path):
    """Owner, 2026-11-22: "if I get disconnected I could restart the server and the game is back, nothing lost": the
    game in play is on disk at every change; after a restart it is the newest save, which Continue loads."""
    from game.table.table import Table

    first = make_table(tmp_path, mode="solo")
    begin_as(first, "roman")
    first.save()
    close(first)
    again = Table(first.contents, first.brain, first.speaker, first.saves, ticker=False, resume=False)
    try:
        last = again.state(HOST)["last_save"]
        assert last["characters"] == ["Roman"]
        again.command(HOST, "load", {"slot": last["id"]})
        assert again.game.phase == "play"
    finally:
        again.stop()
