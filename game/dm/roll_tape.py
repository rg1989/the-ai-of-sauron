"""Deterministic replay of dice rolls across retries of the same reply (game/dm/turn.py).

When a reply executes a dice-rolling act (attack, check, steal) and a later say fails lint, the repair round retries
from the same base state. Wrapping the base RNG in a RollTape lets each attempt replay the exact rolls made on the
same die shapes instead of silently discarding and rerolling different numbers — working for secrets.SystemRandom,
random.Random, and custom test fakes alike.
"""

from game.rules import dice


class RollTape:
    """Records upstream randint(low, high) rolls and replays them from index 0 for each reader."""

    def __init__(self, upstream):
        self.upstream = upstream if upstream is not None else dice.RNG
        self.recorded: list[tuple[int, int, int]] = []

    def reader(self) -> "_TapeReader":
        return _TapeReader(self)


class _TapeReader:
    def __init__(self, tape: RollTape):
        self._tape = tape
        self._pos = 0

    def randint(self, low: int, high: int) -> int:
        recorded = self._tape.recorded
        if self._pos < len(recorded):
            rec_low, rec_high, value = recorded[self._pos]
            if rec_low == low and rec_high == high:
                self._pos += 1
                return value
            del recorded[self._pos :]
        value = self._tape.upstream.randint(low, high)
        recorded.append((low, high, value))
        self._pos += 1
        return value

    def __getattr__(self, name: str):
        return getattr(self._tape.upstream, name)
