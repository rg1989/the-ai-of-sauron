"""End turn, trips and stuck jobs (review findings 3, 6, 15, 16, 17, 23, 24): the fight always goes on.

- End turn while a job runs is kept only for the job of that hero's own turn, and done only on that turn.
- The job count drops under the table lock, so End turn never sees a job that has finished.
- A job that trips on a creature's turn ends that turn: a hero can act again.
- A job stuck past JOB_LIMIT is given up: the toast, the floor opens, a new director takes the next jobs.
"""

import threading
import time

import pytest

from game.dm.turn import LOST
from game.rules import tactics
from game.state.model import Fight
from game.table import director as director_mod
from game.table.director import Stale, Work
from game.table.errors import Refused
from game.table.identity import Player
from tests.table.real_world import real_game
from tests.table.tables import HOST, Clock, Echo, close, make_table

P2 = Player("p2", "")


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


def in_play(table, order):
    table.game = real_game()
    table.game.fight = Fight(order=list(order), move_left=7)
    for player in (HOST, P2):
        table.subscribe(player)
    return table.game


def until(test, timeout=10.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if test():
            return True
        time.sleep(0.01)
    return False


class Gated(Echo):
    """Blocks on the gate for the asks whose prompt has `words` (every ask when None), the first `times` of them."""

    def __init__(self, gate, words=None, times=99):
        super().__init__()
        self.gate = gate
        self.words = words
        self.times = times
        self.waiting = threading.Event()

    def reply(self, system, user):
        if self.times > 0 and (self.words is None or self.words in user):
            self.times -= 1
            self.waiting.set()
            self.gate.wait(10)
        return super().reply(system, user)


def test_end_turn_pressed_on_a_turn_that_began_inside_a_creature_job_is_refused(made):
    gate = threading.Event()
    table = made(brain=Gated(gate, "These creature turns just happened"))
    game = in_play(table, ["roman", "gorp"])
    game.figures["nina"].down = True
    table.command(HOST, "end_turn", {"seat": 1})
    assert until(lambda: table.game.fight.current == "roman" and table.brain.waiting.is_set())
    with pytest.raises(Refused):
        table.command(HOST, "end_turn", {"seat": 1})
    gate.set()
    assert table.idle(10)
    assert table.game.fight.current == "roman" and not table.end_pending


def test_end_turn_pressed_during_my_own_answer_ends_my_turn_once_and_only_mine(made):
    gate = threading.Event()
    table = made(brain=Gated(gate))
    in_play(table, ["roman", "nina", "nib", "gorp"])
    table.command(HOST, "say", {"seat": 1, "text": "Hmm"})
    assert table.command(HOST, "end_turn", {"seat": 1})["pending"] is True
    gate.set()
    assert table.idle(10)
    assert table.game.fight.current == "nina" and not table.end_pending


def test_end_turn_just_after_a_job_finished_ends_the_turn_now(made, monkeypatch):
    table = made()
    in_play(table, ["roman", "nina", "nib", "gorp"])
    finish = director_mod.Director._finish
    done, release = threading.Event(), threading.Event()

    def slow_finish(self, work):
        finish(self, work)
        done.set()
        release.wait(5)

    monkeypatch.setattr(director_mod.Director, "_finish", slow_finish)
    table.command(HOST, "say", {"seat": 1, "text": "Hello"})
    assert done.wait(10)
    table.floor.open()
    answer = table.command(HOST, "end_turn", {"seat": 1})
    release.set()
    assert table.idle(10)
    assert "pending" not in answer
    assert table.game.fight.current == "nina" and not table.end_pending


def test_a_job_of_an_old_game_cannot_take_the_new_games_end_turn(made):
    table = made()
    in_play(table, ["roman", "nina"])
    work = Work(table, table.generation)
    table.generation += 1
    table.end_pending = ("roman", 1)
    with pytest.raises(Stale):
        work.take_end_pending()
    assert table.end_pending == ("roman", 1)


def test_a_trip_on_a_creatures_turn_ends_it_and_a_hero_can_act(made, monkeypatch):
    table = made()
    in_play(table, ["roman", "nib", "nina", "gorp"])

    def broken(*args, **kwargs):
        raise RuntimeError("a bug in the tactics")

    monkeypatch.setattr(tactics, "plan", broken)
    table.command(HOST, "end_turn", {"seat": 1})
    assert table.idle(10)
    monkeypatch.undo()
    assert table.game.fight.current == "nina" and table.floor.view()["open"]
    table.command(P2, "say", {"seat": 2, "text": "Hello?"})
    assert table.idle(10)


def test_a_job_stuck_past_its_limit_is_given_up_and_the_table_goes_on(made):
    gate = threading.Event()
    clock = Clock()
    brain = Gated(gate, times=1)
    table = made(brain=brain, clock=clock)
    q = table.beats.subscribe("watch")
    table.game = real_game()
    table.subscribe(HOST)
    table.command(HOST, "say", {"seat": 1, "text": "Hello"})
    assert brain.waiting.wait(10)
    clock.advance(director_mod.JOB_LIMIT + 1)
    table.tick()
    assert table.floor.view()["busy"] in (None, "screens")
    toasts = [b["text"] for b in list(q.queue) if b and b["kind"] == "toast"]
    assert toasts == [LOST]
    table.floor.open()
    table.command(HOST, "say", {"seat": 1, "text": "Are you there?"})
    assert table.idle(10)
    told = [b for b in list(q.queue) if b and b.get("text") == "The dust settles."]
    assert len(told) == 1
    gate.set()
    time.sleep(0.3)
    assert [b for b in list(q.queue) if b and b.get("text") == "The dust settles."] == told


def test_a_late_end_turn_queues_the_creature_turns_before_the_job_stops_counting(made, monkeypatch):
    """The waiter on idle never wakes between the job's end and the End turn it was holding (the old race)."""
    table = made()
    game = real_game()
    table.game = game
    game.phase = "play"
    game.fight = Fight(order=["roman", "nina", "nib", "gorp"], move_left=7)
    seen = []
    late = director_mod.Director._late_end_turn

    def watched(self):
        seen.append(self.busy())
        late(self)

    monkeypatch.setattr(director_mod.Director, "_late_end_turn", watched)
    gate = threading.Event()
    monkeypatch.setitem(director_mod.jobs.JOBS, "hold", lambda work: gate.wait(5))
    table.director.add("hold")
    table.end_pending = director_mod.turn_of(game)
    gate.set()
    assert table.idle(10)
    assert seen == [True]
    assert table.game.fight.current == "nina"
