"""Who the DM is answering while it thinks (game/table/addressed.py; owner, 2026-11-23: "show some sort of chat
bubble with three dots ... as if it's typing while he's thinking"): the person a player's words name, else the one
who last spoke with the party and stands close by; the floor shows it as `who` while the DM thinks, so every screen
puts the same typing bubble over the same figure."""

import threading

from game.state.model import Line
from game.table.addressed import addressed
from game.table.floor import Floor
from tests.table.real_world import real_content, real_game
from tests.table.sorting_tables import BY_MAPLE, OTHER, Sorts, close, sorting_table
from tests.table.tables import HOST, Echo


def test_a_person_named_is_addressed_by_any_of_their_names():
    content, game = real_content(), real_game(BY_MAPLE)
    assert addressed(game, content, "roman", "Maple, are these your pies?") == "maple"
    assert addressed(game, content, "roman", "Excuse me, Mayor Butterbun") == "mayor"


def test_with_no_name_the_last_one_who_spoke_close_by_is_addressed():
    content, game = real_content(), real_game(BY_MAPLE)
    assert addressed(game, content, "roman", "And then what happened?") is None
    game.log.append(Line(1, "maple", "Maple Crumbsworth", "My pies! Gone!", game.zone))
    assert addressed(game, content, "roman", "And then what happened?") == "maple"
    game.figures["maple"].cell = (1, 1)  # walked far off
    assert addressed(game, content, "roman", "And then what happened?") is None


def test_the_floor_shows_who_while_the_dm_thinks_and_forgets_it_when_open():
    floor = Floor()
    floor.busy("dm", who="maple")
    assert floor.view()["who"] == "maple"
    floor.open()
    assert "who" not in floor.view()


def test_saying_something_closes_the_floor_with_who_the_dm_answers(tmp_path):
    started, release = threading.Event(), threading.Event()

    class Slow(Echo):
        def reply(self, system, user, room=0):
            started.set()
            release.wait(5)
            return super().reply(system, user, room)

    table, _, _ = sorting_table(tmp_path, Sorts(OTHER), heroes=BY_MAPLE, brain=Slow())
    try:
        table.command(HOST, "say", {"seat": 1, "text": "Maple, who took your pies?"})
        assert started.wait(5)
        view = table.floor.view()
        assert (view["busy"], view["who"]) == ("dm", "maple")
        release.set()
        assert table.idle(10)
    finally:
        release.set()
        close(table)
