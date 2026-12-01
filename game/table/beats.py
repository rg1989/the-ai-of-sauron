"""Beats: the numbered story events every screen plays in order (docs/contracts.md section 3).

make() numbers a beat with the next seq and the game's current v. The seq counter is Beats' own and only rises:
past the game's seq when one is loaded, across a new game (which starts at seq 0), and across a job's older copy
of the game swapped in; the game's seq is set to it, so the snapshot carries it. Screens and the floor compare by
seq, so a seq is never given twice. publish() logs beats (the last LOG_SIZE) and puts each on the queue of every
open event stream. Thread-safe with one small lock of its own. The only calls made under it are Queue.put on
unbounded queues, which never block; doing them under the lock keeps every stream in the same order.
"""

import queue
import threading
from collections import deque
from collections.abc import Callable

from game.state.model import Game

LOG_SIZE = 300


class Beats:
    def __init__(self, game_ref: Callable[[], Game]):
        """`game_ref` returns the game being played now (a new game replaces it)."""
        self._game = game_ref
        self._lock = threading.Lock()
        self._log: deque[dict] = deque(maxlen=LOG_SIZE)
        self._queues: dict[queue.Queue, str] = {}  # queue -> player id
        self._seq = 0

    def make(self, kind: str, **fields) -> dict:
        """A beat of this kind with the next seq. Fields may set "v" (a beat made before its commit)."""
        with self._lock:
            game = self._game()
            self._seq = max(self._seq, game.seq) + 1
            game.seq = self._seq
            beat = {"seq": self._seq, "v": game.v, "kind": kind}
        beat.update(fields)
        return beat

    def last_seq(self) -> int:
        """The seq of the last beat made (0 before the first)."""
        with self._lock:
            return self._seq

    def line(self, by: str, name: str, text: str, mood: str, audio: str | None, ms: int, **fields) -> dict:
        """A spoken line: `by` is a figure id on the board or "narrator"; `audio` the URL, None for text only."""
        return self.make("line", by=by, name=name, text=text, mood=mood, audio=audio, ms=ms, **fields)

    def roll(
        self,
        who: str,
        what: str,
        label: str,
        dice: list[int],
        bonus: int,
        total: int,
        against: str,
        ok: bool,
        crit: bool,
        damage: int | None = None,
        **fields,
    ) -> dict:
        return self.make(
            "roll",
            who=who,
            what=what,
            label=label,
            dice=list(dice),
            bonus=bonus,
            total=total,
            against=against,
            ok=ok,
            crit=crit,
            damage=damage,
            **fields,
        )

    def cue(self, cue: str, **fields) -> dict:
        """Something shown on the board: walk, attack, hit, miss, drop, pick_up, give, flee, burst, spawn, travel,
        emote, turn."""
        return self.make("cue", cue=cue, **fields)

    def cutscene(self, on: bool, **fields) -> dict:
        return self.make("cutscene", on=on, **fields)

    def state(self, snapshot: dict) -> dict:
        """Only the new state: nothing to play."""
        return self.make("state", state=snapshot)

    def subscribe(self, who: str) -> queue.Queue:
        q: queue.Queue = queue.Queue()
        with self._lock:
            self._queues[q] = who
        return q

    def unsubscribe(self, q: queue.Queue) -> None:
        with self._lock:
            self._queues.pop(q, None)

    def subscribers(self) -> list[str]:
        """The player id of every open stream (a player with two screens is listed twice)."""
        with self._lock:
            return list(self._queues.values())

    def publish(self, beats: list[dict | None]) -> None:
        """Log each beat and put it on every stream's queue, in order. None ends every stream."""
        with self._lock:
            for beat in beats:
                if beat is not None:
                    self._log.append(beat)
                for q in self._queues:
                    q.put(beat)

    def log(self) -> list[dict]:
        with self._lock:
            return list(self._log)

    def recent_lines(self, n: int) -> list[dict]:
        """The last n line beats, without their state, for a screen that just opened."""
        with self._lock:
            lines = [b for b in self._log if b.get("kind") == "line"]
        return [_without_state(b) for b in lines[-n:]] if n > 0 else []

    def reset(self) -> None:
        """A new game, once it is the current one: forget the log and lift its seq to the last one given, so its
        snapshot never goes back. Open streams stay."""
        with self._lock:
            self._log.clear()
            game = self._game()
            game.seq = max(game.seq, self._seq)


def _without_state(beat: dict) -> dict:
    return {k: v for k, v in beat.items() if k != "state"}
