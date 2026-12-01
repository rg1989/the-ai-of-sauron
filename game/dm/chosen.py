"""The brain the table is given: each reply goes to the provider the host's settings name at that moment, so a change
holds from the DM's next answer (LESSONS R41: a setting is read at the moment it is used).

    ChosenBrain(store, make=providers.make).reply(system, user) -> the reply object   (BrainError as every provider)
    .last                     the seconds and tokens of the last answer, and which provider gave it
    .asker_for(id, deadline)  a provider as the settings have it now, for the settings' Test
A provider is made again only when its settings change (its model, address or key).
"""

import threading

from game.dm import providers


class ChosenBrain:
    def __init__(self, store, make=providers.make):
        self._store = store
        self._make = make
        self._lock = threading.Lock()
        self._made: tuple | None = None  # (provider id, key, model, address)
        self._asker = None

    def reply(self, system: str, user: str, room: int = 0) -> dict:
        """`room`: the least reply length this answer needs (game/dm/reply_room.py); 0: the provider's own."""
        return self._now().reply(system, user, room=room) if room else self._now().reply(system, user)

    @property
    def last(self) -> dict:
        asker, made = self._asker, self._made
        if asker is None or made is None:
            return {}
        return {**(getattr(asker, "last", {}) or {}), "provider": made[0]}

    def asker_for(self, pid: str, **more):
        found = self._store.provider(pid)
        return self._make(pid, found["key"], found["model"], found["address"], **more)

    def _now(self):
        pid = self._store.brain()
        found = self._store.provider(pid)
        wanted = (pid, found["key"], found["model"], found["address"])
        with self._lock:
            if wanted != self._made:
                self._asker = self._make(pid, found["key"], found["model"], found["address"])
                self._made = wanted
            return self._asker
