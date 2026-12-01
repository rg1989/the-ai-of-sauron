"""The game's port (game/server/port.py): `make` asks before it stops a game already running there; `make stop`
stops it without asking. The game's `uv run` wrapper is woken with it (a game suspended with Ctrl+Z hears nothing
until woken), a port held by another app is left alone and named, a game that does not end is killed. No real process
is touched: the machine is a fake."""

import io
import signal

from game.server import port


class Machine:
    """The machine as port.py sees it: who listens on a port, each process's command line and parent, signals."""

    def __init__(self, listening, commands, parents, dies_on=(signal.SIGTERM,)):
        self.listening = dict(listening)  # port -> [pid]
        self.commands = commands
        self.parents = parents
        self.dies_on = dies_on
        self.sent = []

    def listeners(self, number):
        return list(self.listening.get(number, []))

    def command(self, pid):
        return self.commands.get(pid, "")

    def parent(self, pid):
        return self.parents.get(pid)

    def send(self, pid, sig):
        self.sent.append((pid, sig))
        if sig in self.dies_on:
            for pids in self.listening.values():
                if pid in pids:
                    pids.remove(pid)


GAME = {2310: "/repo/.venv/bin/python3 -m game", 2309: "uv run python -m game", 2308: "-zsh"}
PARENTS = {2310: 2309, 2309: 2308}
OTHER = {77: "/Applications/Other.app/Contents/MacOS/Other"}
NO_WAIT = {"wait": lambda: None}


def stopped(machine, number=8800):
    out = io.StringIO()
    code = port.stop_on(number, machine, out, **NO_WAIT)
    return code, out.getvalue()


def freed(machine, answer, number=8800):
    out = io.StringIO()
    asked = []

    def ask(question):
        asked.append(question)
        return answer

    held = port.free_for_game(number, machine, out, ask, **NO_WAIT)  # None: the game may start; else an exit code
    return held is None, out.getvalue(), asked, held


def test_only_the_game_counts_as_the_game():
    assert port.is_game("/repo/.venv/bin/python3 -m game")
    assert port.is_game("uv run python -m game")
    assert not port.is_game("python -m game.content check")
    assert not port.is_game("python3 -m http.server 8800")
    assert not port.is_game("/Applications/Other.app/Contents/MacOS/Other")


def test_the_port_is_the_games_own():
    assert port.port_of({}) == 8800
    assert port.port_of({"DM_PORT": "8801"}) == 8801


def test_make_stop_with_nothing_on_the_port_says_so():
    machine = Machine({}, GAME, PARENTS)
    code, said = stopped(machine)
    assert code == 0 and machine.sent == []
    assert "not running" in said


def test_make_stop_wakes_the_game_and_its_wrapper_and_ends_the_game():
    machine = Machine({8800: [2310]}, GAME, PARENTS)
    code, said = stopped(machine)
    assert code == 0
    assert (2310, signal.SIGCONT) in machine.sent and (2309, signal.SIGCONT) in machine.sent
    assert (2310, signal.SIGTERM) in machine.sent
    assert (2309, signal.SIGTERM) not in machine.sent  # the wrapper ends with its game: one stop, no second signal
    assert all(pid != 2308 for pid, _ in machine.sent)  # the shell it was started from stays
    assert "stopped" in said.lower()


def test_make_stop_leaves_another_app_alone_and_names_it():
    machine = Machine({8800: [77]}, OTHER, {77: 1})
    code, said = stopped(machine)
    assert code == 1 and machine.sent == []
    assert "Other" in said and "8800" in said


def test_a_game_that_does_not_end_is_killed():
    machine = Machine({8800: [2310]}, GAME, PARENTS, dies_on=(signal.SIGKILL,))
    code, _ = stopped(machine)
    assert code == 0
    assert (2310, signal.SIGKILL) in machine.sent


def test_make_starts_at_once_on_a_free_port_and_asks_nothing():
    ready, said, asked, _ = freed(Machine({}, GAME, PARENTS), answer=False)
    assert ready and asked == []
    assert "8800" in said and "free" in said


def test_make_asks_before_it_stops_a_running_game_and_stops_it_on_yes():
    machine = Machine({8800: [2310]}, GAME, PARENTS)
    ready, said, asked, _ = freed(machine, answer=True)
    assert ready and len(asked) == 1 and "8800" in asked[0]
    assert (2310, signal.SIGTERM) in machine.sent
    assert "stopped" in said.lower()


def test_make_leaves_a_running_game_alone_on_no_and_says_where_it_plays():
    machine = Machine({8800: [2310]}, GAME, PARENTS)
    ready, said, _, code = freed(machine, answer=False)
    assert not ready and code == 0 and machine.sent == []  # a choice, not a failure
    assert "http://localhost:8800" in said


def test_another_app_is_named_short():
    long = (
        "/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python -m http.server"
    )
    machine = Machine({8800: [5]}, {5: long}, {5: 1})
    _, said = stopped(machine)
    assert "Python -m http.server (pid 5)" in said and "/Library" not in said


def test_make_never_asks_to_stop_another_app():
    machine = Machine({8800: [77]}, OTHER, {77: 1})
    ready, said, asked, code = freed(machine, answer=True)
    assert not ready and code == 1 and asked == [] and machine.sent == []
    assert "Other" in said and "DM_PORT" in said
