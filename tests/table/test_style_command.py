"""The host moves a DM style slider: POST /api/style {slider, level} (game/table/style_command.py), in the lobby and
in play; one state beat {"what": "style", slider, level}; a guest is refused; an unknown slider or a level past the
slider's top is refused with words a player can act on."""

import pytest

from game.table.errors import Refused
from game.table.identity import Player
from tests.table.real_world import real_game
from tests.table.tables import HOST, close, make_table

GUEST = Player("guest-1", "")


@pytest.fixture
def table(tmp_path):
    made = make_table(tmp_path)
    made.subscribe(HOST)
    made.subscribe(GUEST)
    yield made
    close(made)


def refused(table, player, **args) -> Refused:
    with pytest.raises(Refused) as caught:
        table.command(player, "style", args)
    return caught.value


def test_the_host_moves_a_slider_with_one_state_beat(table):
    queue = table.subscribe(GUEST)
    table.command(HOST, "style", {"slider": "gore", "level": 3})
    beats = []
    while not queue.empty():
        beats.append(queue.get_nowait())
    moved = [b for b in beats if b and b.get("kind") == "state" and b.get("what") == "style"]
    assert len(moved) == 1 and (moved[0]["slider"], moved[0]["level"]) == ("gore", 3)
    gore = next(s for s in moved[0]["state"]["style"]["sliders"] if s["id"] == "gore")
    assert gore["level"] == 3
    before = table.game.v
    table.command(HOST, "style", {"slider": "gore", "level": 3})
    assert table.game.v == before  # the same level: no second beat


def test_only_the_host_moves_the_sliders(table):
    why = refused(table, GUEST, slider="gore", level=3)
    assert why.status == 403


def test_an_unknown_slider_or_a_level_past_the_top_is_refused(table):
    assert "There is no such slider" in refused(table, HOST, slider="spice", level=1).reason
    why = refused(table, HOST, slider="adult", level=4)  # the Dappled Downs is not rated for adults
    assert why.status == 400 and "Adult content goes from 0 to 2" in why.reason
    assert refused(table, HOST, slider="gore", level="lots").status == 400


def test_the_server_takes_the_style_command():
    """It was missing from the server's list on the first look at the screen: the slider moved and nothing was sent
    on (game/server/http.py COMMANDS)."""
    from game.server.http import COMMANDS

    assert "style" in COMMANDS


def test_the_sliders_move_while_the_game_is_paused(table):
    """Settings is in the game menu, which pauses the table while it is open (game/table/pausing.py ALLOWED)."""
    table.game = real_game()  # a game in play: Settings is in the game menu, which pauses the table
    table.command(HOST, "pause", {"on": True})
    assert table.state(HOST)["paused"]
    table.command(HOST, "style", {"slider": "gore", "level": 2})
    assert table.game.style["gore"] == 2
