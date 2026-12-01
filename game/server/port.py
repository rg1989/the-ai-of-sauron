"""The game's port: who holds it, and stopping the game that does (never another app).

`make` (game/__main__.py) asks before it stops a game already running there; `make stop` (python -m game.server.port)
stops it without asking. The game is `python -m game`; its `uv run` wrapper is woken with it (a game suspended with
Ctrl+Z hears nothing until woken) and ends with it. A game that does not end is killed. A port held by any other app
is left alone and named.

    is_game(command) -> bool                    the command line of `python -m game` or its `uv run` wrapper
    port_of(env) -> int                         DM_PORT, else 8800 (as game/config.py)
    free_for_game(port, machine, out, ask) -> None | exit code   None when the game may start: the port was free, or
                                                the game on it was stopped on a yes; 0 when the host keeps it running;
                                                1 when another app holds it or the game will not stop; ask(q) -> bool
    stop_on(port, machine, out) -> exit code    `make stop`
    ask_in_terminal(question) -> bool           y or yes; no answer (not a terminal, Ctrl+C) is a no
    Machine                                     this Mac: lsof, ps and os.kill
"""

import os
import signal
import subprocess
import sys
import time

from game.start_lines import step

TRIES = 50  # looks at the port, WAIT apart, before a game that will not end is killed
WAIT = 0.1  # seconds


def is_game(command: str) -> bool:
    words = command.split()
    return any(word == "-m" and after == "game" for word, after in zip(words, words[1:], strict=False))


def port_of(env) -> int:
    return int(env.get("DM_PORT") or 8800)


class Machine:
    """This Mac: lsof for who listens on a port, ps for a process's command line and parent, os.kill for signals."""

    def listeners(self, port):
        found = _run(["lsof", "-nP", "-t", f"-iTCP:{port}", "-sTCP:LISTEN"])
        return [int(pid) for pid in found.split()]

    def command(self, pid):
        return _run(["ps", "-o", "command=", "-p", str(pid)]).strip()

    def parent(self, pid):
        text = _run(["ps", "-o", "ppid=", "-p", str(pid)]).strip()
        return int(text) if text else None

    def send(self, pid, sig):
        try:
            os.kill(pid, sig)
        except ProcessLookupError:
            pass  # it ended already


def _run(args):
    try:
        return subprocess.run(args, capture_output=True, text=True, check=False).stdout
    except FileNotFoundError:
        return ""


def _sleep():
    time.sleep(WAIT)


def _others(pids, machine):
    """What holds the port that is not the game, named: '' when the game alone holds it."""
    others = [pid for pid in pids if not is_game(machine.command(pid))]
    return ", ".join(f"{_short(machine.command(pid))} (pid {pid})" for pid in others)


def _short(command: str) -> str:
    """An app's name and arguments without its folders, at most 60 letters: 'Python -m http.server 8800'."""
    head = command.split(" -")[0]
    text = f"{os.path.basename(head)} {command[len(head) :].strip()}".strip() or "an app"
    return text if len(text) <= 60 else text[:57] + "..."


def _wrappers(pids, machine):
    """The `uv run` wrappers above the game's processes (never the shell they were started from)."""
    found = []
    for pid in pids:
        parent = machine.parent(pid)
        if parent and is_game(machine.command(parent)) and parent not in pids + found:
            found.append(parent)
    return found


def _freed(port, machine, wait):
    for _ in range(TRIES):
        if not machine.listeners(port):
            return True
        wait()
    return not machine.listeners(port)


def _stop(port, pids, machine, wait) -> bool:
    """Wake the game and its wrappers, end the game (its wrapper ends with it); kill all of them if it lingers."""
    wrappers = _wrappers(pids, machine)
    for pid in pids + wrappers:
        machine.send(pid, signal.SIGCONT)
    for pid in pids:
        machine.send(pid, signal.SIGTERM)
    if _freed(port, machine, wait):
        return True
    for pid in pids + wrappers:
        machine.send(pid, signal.SIGKILL)
    return _freed(port, machine, wait)


def free_for_game(port, machine, out, ask, wait=_sleep) -> int | None:
    pids = machine.listeners(port)
    if not pids:
        step(f"Port {port} is free", out)
        return None
    others = _others(pids, machine)
    if others:
        step(f"Port {port} is taken by {others}. Close it, or start on another port: DM_PORT=8801 make", out, ok=False)
        return 1
    if not ask(f"  ? A game is already running on port {port}. Stop it and start a new one? [y/N] "):
        step(f"Left it running: play at http://localhost:{port}", out)
        return 0
    if not _stop(port, pids, machine, wait):
        step(f"The game on port {port} did not stop: try make stop", out, ok=False)
        return 1
    step("Stopped the game that was running", out)
    return None


def stop_on(port, machine, out, wait=_sleep) -> int:
    pids = machine.listeners(port)
    if not pids:
        step(f"The game is not running on port {port}", out)
        return 0
    others = _others(pids, machine)
    if others:
        step(f"Port {port} is held by {others}, not the game: left alone", out, ok=False)
        return 1
    if not _stop(port, pids, machine, wait):
        step(f"The game on port {port} did not stop", out, ok=False)
        return 1
    step(f"Stopped the game on port {port}", out)
    return 0


def ask_in_terminal(question: str) -> bool:
    if not sys.stdin.isatty():
        return False
    try:
        return input(question).strip().lower() in ("y", "yes")
    except (EOFError, KeyboardInterrupt):
        print()
        return False


if __name__ == "__main__":
    sys.exit(stop_on(port_of(os.environ), Machine(), sys.stdout))
