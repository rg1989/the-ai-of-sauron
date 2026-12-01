"""Lightweight background workers for the table:
- `Background`: runs non-blocking post-turn tasks (such as NPC feelings evaluation) off the director's critical path
  so the floor opens immediately once the DM's answer is settled.
- `Saver`: coalescing single-writer background thread for persisting game snapshots to disk off `table.lock`.
"""

import logging
import queue
import threading
from collections.abc import Callable

log = logging.getLogger("game.table.bg")


class Background:
    """Single daemon thread for fire-and-forget tasks; tests wait for it via `wait_idle()`."""

    def __init__(self, name: str = "table-bg"):
        self._queue: queue.Queue = queue.Queue()
        self._cond = threading.Condition()
        self._pending = 0
        self._stopped = False
        self._thread = threading.Thread(target=self._loop, name=name, daemon=True)
        self._thread.start()

    def submit(self, fn: Callable[[], None]) -> None:
        with self._cond:
            if self._stopped:
                return
            self._pending += 1
            self._queue.put(fn)

    def wait_idle(self, timeout: float = 10.0) -> bool:
        with self._cond:
            return self._cond.wait_for(lambda: self._pending == 0, timeout)

    def stop(self, timeout: float = 5.0) -> None:
        with self._cond:
            if self._stopped:
                return
            self._stopped = True
            self._queue.put(None)
        self._thread.join(timeout)

    def _loop(self) -> None:
        while (fn := self._queue.get()) is not None:
            try:
                fn()
            except Exception:  # noqa: BLE001 - a background task must never kill its worker
                log.exception("background task failed")
            finally:
                with self._cond:
                    self._pending = max(0, self._pending - 1)
                    if self._pending == 0:
                        self._cond.notify_all()


class Saver:
    """Coalescing background saver: rapid publishes replace the pending payload so only the latest hits disk."""

    def __init__(self, name: str = "table-save"):
        self._cond = threading.Condition()
        self._latest: Callable[[], None] | None = None
        self._writing = False
        self._stopped = False
        self._thread = threading.Thread(target=self._loop, name=name, daemon=True)
        self._thread.start()

    def schedule(self, write_fn: Callable[[], None]) -> None:
        with self._cond:
            if self._stopped:
                return
            self._latest = write_fn
            self._cond.notify_all()

    def flush(self, timeout: float = 5.0) -> bool:
        with self._cond:
            return self._cond.wait_for(lambda: self._latest is None and not self._writing, timeout)

    def stop(self, timeout: float = 5.0) -> None:
        with self._cond:
            if self._stopped:
                return
            self._stopped = True
            self._cond.notify_all()
        self._thread.join(timeout)

    def _loop(self) -> None:
        while True:
            with self._cond:
                while self._latest is None and not self._stopped:
                    self._cond.wait()
                if self._latest is None and self._stopped:
                    return
                fn = self._latest
                self._latest = None
                self._writing = True
            try:
                fn()
            except Exception:  # noqa: BLE001 - disk error already logged by caller; worker keeps running
                log.exception("background save failed")
            finally:
                with self._cond:
                    self._writing = False
                    if self._latest is None:
                        self._cond.notify_all()
