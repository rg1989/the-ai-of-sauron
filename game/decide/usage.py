"""The neurons the decider spent today (UTC), kept in one small file for the whole Mac: the daily cap's count.

    Usage(path, clock=time.time, broken_as=0.0)    clock: seconds since 1970 (tests move it); broken_as: the
                                    count taken for a file whose neurons are not a number >= 0 (the decider
                                    passes its cap: a broken file stops the asks, never the game)
    .today() -> float               the neurons spent on today's UTC day (0 on a new day, or with no file)
    .add(neurons) -> float          count a call's neurons; returns today's total

The file is {"day": "YYYY-MM-DD", "neurons": n}. It is read on every call, so other runs on this Mac count too. The
writer makes the folder; a disk that refuses is logged and the count is kept in memory for this run.
"""

import json
import logging
import math
import os
import threading
import time
from datetime import UTC, datetime
from pathlib import Path

log = logging.getLogger("game.decide")


class Usage:
    def __init__(self, path, clock=time.time, broken_as: float = 0.0):
        self.path = Path(path)
        self.clock = clock
        self.broken_as = float(broken_as)
        self._lock = threading.Lock()
        self._mine = ("", 0.0)  # (day, neurons) as this run last counted them

    def day(self) -> str:
        return datetime.fromtimestamp(self.clock(), UTC).strftime("%Y-%m-%d")

    def today(self) -> float:
        with self._lock:
            return self._count(self.day())

    def add(self, neurons: float) -> float:
        with self._lock:
            day = self.day()
            total = self._count(day) + neurons
            self._mine = (day, total)
            self._write(day, total)
            return total

    def _count(self, day: str) -> float:
        kept = self._read()
        on_file = self._neurons(kept.get("neurons", 0)) if kept.get("day") == day else 0.0
        mine = self._mine[1] if self._mine[0] == day else 0.0
        return max(on_file, mine)

    def _neurons(self, value) -> float:
        """A count on file: a real number, finite and not below 0; anything else is the broken count."""
        ok = isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value) and value >= 0
        if not ok:
            log.error("decider usage in %s holds %r, not a count: taken as %.0f", self.path, value, self.broken_as)
            return self.broken_as
        return float(value)

    def _read(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def _write(self, day: str, neurons: float) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            spare = self.path.with_name(f"{self.path.name}.{os.getpid()}.tmp")
            spare.write_text(json.dumps({"day": day, "neurons": round(neurons, 3)}), encoding="utf-8")
            os.replace(spare, self.path)
        except OSError as err:
            log.error("decider usage could not be written to %s: %s", self.path, err)
