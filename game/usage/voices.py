"""The Voices row of the Usage tab: ElevenLabs' characters left, read with the stored key (a free read, no character
spent) and kept KEEP seconds, so opening the tab again and again asks ElevenLabs at most once a minute.

    VoiceBalance(key, read=elevenlabs.balance, clock=time.monotonic)
        key() -> the ElevenLabs key now (game/settings.py Settings.eleven()["key"]): a new key is read at once
    .view() -> {"used", "limit", "unit": "characters", "resets", "plan"} | {"off": <why in plain words>}

A failure is kept the same 60 s (a key without the permission is not asked again and again). What ElevenLabs or
the transport said is logged by its kind only and never shown: the row's words are ours, never the key.
"""

import logging
import threading
import time
import urllib.error
from collections.abc import Callable

from game.voice import elevenlabs

log = logging.getLogger("game.usage")

KEEP = 60  # seconds a read is kept
NO_KEY = "No ElevenLabs key is set."
NO_PERMISSION = (
    "The ElevenLabs key may not read the account. On elevenlabs.io give the key the User permission to see this."
)
NO_ANSWER = "ElevenLabs did not answer. Try Refresh in a minute."
REFUSED = (401, 403)


class VoiceBalance:
    def __init__(self, key: Callable[[], str], read=elevenlabs.balance, clock=time.monotonic):
        self.key = key
        self.read = read
        self.clock = clock
        self._lock = threading.Lock()
        self._kept: tuple | None = None  # (key, when, row)

    def view(self) -> dict:
        key = self.key() or ""
        if not key:
            return {"off": NO_KEY}
        with self._lock:
            kept = self._kept
            if kept and kept[0] == key and self.clock() - kept[1] < KEEP:
                return dict(kept[2])
            row = self._read(key)
            self._kept = (key, self.clock(), row)
            return dict(row)

    def _read(self, key: str) -> dict:
        try:
            found = self.read(key)
        except urllib.error.HTTPError as err:
            log.warning("ElevenLabs balance: HTTP %s", err.code)
            return {"off": NO_PERMISSION if err.code in REFUSED else NO_ANSWER}
        except Exception as err:  # noqa: BLE001 - every other failure is the same to the host: no answer
            log.warning("ElevenLabs balance: %s", type(err).__name__)
            return {"off": NO_ANSWER}
        return {**found, "unit": "characters"}
