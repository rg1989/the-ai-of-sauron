"""The players connected to the table, in memory: their open event streams, when the last one closed, and names.

A player is online while a stream is open, and for GRACE seconds after the last one closes: a page reload must not
drop them. Time is passed in. HTTP threads call this, so it has one small lock of its own.
"""

import threading
from dataclasses import dataclass

GRACE = 10.0  # seconds


@dataclass
class _Client:
    name: str = ""
    streams: int = 0
    left: float | None = None  # when the last stream closed
    page: str = ""


class Clients:
    def __init__(self):
        self._lock = threading.Lock()
        self._all: dict[str, _Client] = {}

    def opened(self, who: str, name: str = "", page: str = "") -> None:
        """A stream of this player opened. A name or page id given replaces the old one."""
        if not who:
            return
        with self._lock:
            client = self._all.setdefault(who, _Client())
            client.streams += 1
            if name:
                client.name = name[:24]
            if page:
                client.page = page[:64]

    def closed(self, who: str, now: float) -> None:
        """A stream of this player closed. A player never opened is ignored."""
        with self._lock:
            client = self._all.get(who)
            if client is None:
                return
            client.streams = max(0, client.streams - 1)
            client.left = now

    def online(self, who: str, now: float) -> bool:
        with self._lock:
            client = self._all.get(who)
            if client is None:
                return False
            if client.streams:
                return True
            return client.left is not None and now - client.left < GRACE

    def name(self, who: str) -> str:
        with self._lock:
            client = self._all.get(who)
            return client.name if client else ""

    def set_name(self, who: str, name: str) -> None:
        if not who:
            return
        with self._lock:
            self._all.setdefault(who, _Client()).name = name[:24]

    def ids(self) -> list[str]:
        """Every player seen since the server started."""
        with self._lock:
            return list(self._all)
