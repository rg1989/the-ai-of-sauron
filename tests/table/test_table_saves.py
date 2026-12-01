"""The table on disk and while a job runs (review findings 7, 12, 18, 19, 20, 21, 22, 25).

- Every state beat is saved: a restart in the lobby is the menu, and v never goes back.
- A save the disk refuses is logged; the game and the job go on. A save that cannot be read is kept aside.
- A restart inside a cutscene (or before the start scene) plays the scene again, so it ends in `played`.
- What a command changes while a job runs (a name, the host) survives the job's publish.
- The floor stops waiting for a screen that went away.
- A job reads the table's floor and clients under the lock.
"""

import threading
import time

import pytest

from game.state.model import Seat
from game.table import setup
from game.table.director import Work
from game.table.identity import Player
from tests.table.real_world import real_game
from tests.table.tables import HOST, Clock, Echo, close, make_table

P2 = Player("p2", "")
SNEEZE = "great-sneeze"


@pytest.fixture
def made(tmp_path):
    tables = []

    def make(**kw):
        table = make_table(tmp_path, **kw)
        tables.append(table)
        return table

    yield make
    for table in tables:
        close(table)


class Gated(Echo):
    def __init__(self, gate):
        super().__init__()
        self.gate = gate
        self.waiting = threading.Event()

    def reply(self, system, user):
        self.waiting.set()
        self.gate.wait(10)
        return super().reply(system, user)


def test_a_restart_in_the_lobby_is_the_menu_with_its_host_and_the_last_v(made):
    table = made()
    table.subscribe(HOST)
    table.command(HOST, "claim", {"hero": "roman"})
    v = table.game.v
    close(table)
    again = made(mode=None)
    assert again.game.phase == "menu" and again.game.seats == [] and again.game.host == "host"
    assert again.game.v == v


def test_a_save_the_disk_refuses_does_not_stop_the_game(made, monkeypatch):
    table = made()
    table.game = real_game()
    table.subscribe(HOST)

    def full(*args):
        raise OSError("disk full")

    monkeypatch.setattr(table, "save", full)
    table.command(HOST, "say", {"seat": 1, "text": "Hello"})
    assert table.idle(10)
    assert table.floor.view()["busy"] in (None, "screens")
    assert [ln.text for ln in table.game.log][-1] == "The dust settles."


def test_a_save_that_cannot_be_read_is_kept_aside(tmp_path):
    saves = tmp_path / "saves"
    saves.mkdir()
    (saves / "current.json").write_text("{ not json", encoding="utf-8")
    table = make_table(tmp_path)
    try:
        assert table.game.phase == "lobby"
        kept = list(saves.glob("current.bad-*.json"))
        assert len(kept) == 1 and kept[0].read_text(encoding="utf-8") == "{ not json"
    finally:
        close(table)


def test_a_restart_inside_the_start_cutscene_plays_it_again(tmp_path):
    gate = threading.Event()
    first = make_table(tmp_path, brain=Gated(gate))
    try:
        first.subscribe(HOST)
        first.command(HOST, "claim", {"hero": "roman"})
        first.command(HOST, "begin", {})
        assert first.brain.waiting.wait(10)
        assert first.game.cutscene == SNEEZE
        again = make_table(tmp_path)
        try:
            assert again.idle(10)
            assert SNEEZE in again.game.played and again.game.cutscene is None
        finally:
            close(again)
    finally:
        gate.set()
        close(first)


def test_a_game_saved_after_begin_but_before_its_start_scene_plays_it(tmp_path):
    table = make_table(tmp_path)
    table.game.seats = [Seat(1, "roman", "host", "Roman")]
    setup.begin(table.game, table.content)
    table.save()
    close(table)
    again = make_table(tmp_path)
    try:
        assert again.idle(10)
        assert SNEEZE in again.game.played
    finally:
        close(again)


def test_a_name_and_the_host_set_while_a_job_runs_survive_it(made):
    gate = threading.Event()
    table = made(brain=Gated(gate))
    table.game = real_game()
    table.game.host = "p2"
    table.subscribe(P2)
    table.command(P2, "say", {"seat": 2, "text": "Hello"})
    assert table.brain.waiting.wait(10)
    table.command(P2, "name", {"name": "Zed"})
    table.subscribe(HOST)
    gate.set()
    assert table.idle(10)
    assert [s.owner_name for s in table.game.seats] == ["", "Zed"]
    assert table.game.host == "host"


def test_the_floor_stops_waiting_for_a_screen_that_went_away(made):
    clock = Clock()
    table = made(clock=clock)
    table.game = real_game()
    table.subscribe(HOST)
    guest = table.subscribe(P2)
    table.command(HOST, "say", {"seat": 1, "text": "Hello"})
    assert table.idle(10)
    table.command(HOST, "heard", {"seq": table.beats.last_seq()})
    table.unsubscribe(P2, guest)
    clock.advance(11)
    table.tick()
    assert table.floor.view()["open"]


def test_a_job_reads_the_table_under_its_lock(made):
    table = made()
    table.game = real_game()
    work = Work(table, table.generation)
    seen = []
    with table.lock:
        reader = threading.Thread(target=lambda: seen.append(work.stage.view(work.game)))
        reader.start()
        time.sleep(0.1)
        assert not seen
    reader.join(5)
    assert seen and "floor" in seen[0]
