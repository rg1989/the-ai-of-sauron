"""The engine the speaker is given: each line is voiced on the engine the host's settings name at that moment, so a
change holds from the next line.

    ChosenEngine(store, kokoro_dir=None, make=None)
    current() -> the engine chosen now (made once and kept, so Kokoro's model loads once; ElevenLabs is made again
                 when its key or model changes)
    engine_for(id) -> that engine, chosen or not (the settings' Test)
    warm(), synth(text, mood, spec), name, voice_key, keeps, prepares: those of current()
The speaker asks current() once a line and uses that engine for the whole line (the spec, the kept clip, the
sound), so a change in the middle of a line never mixes two engines. make(id) -> engine is injected by tests.
"""

import threading
from pathlib import Path

from game.voice.engines import make_engine


class ChosenEngine:
    def __init__(self, store, kokoro_dir: Path | None = None, make=None):
        self._store = store
        self._kokoro_dir = Path(kokoro_dir) if kokoro_dir is not None else Path("data") / "kokoro"
        self._make = make or self._real
        self._lock = threading.Lock()
        self._made: dict[str, tuple[tuple, object]] = {}  # engine id -> (what it was made with, the engine)

    def current(self):
        return self.engine_for(self._store.voice())

    def engine_for(self, eid: str):
        wanted = (eid, *self._store.eleven().values()) if eid == "elevenlabs" else (eid,)
        with self._lock:
            made = self._made.get(eid)
            if made is None or made[0] != wanted:
                made = (wanted, self._make(eid))
                self._made[eid] = made
            return made[1]

    def warm(self) -> None:
        self.current().warm()

    def synth(self, text: str, mood: str, spec: dict) -> bytes:
        return self.current().synth(text, mood, spec)

    @property
    def name(self) -> str:
        return getattr(self.current(), "name", "")

    @property
    def voice_key(self) -> str:
        return getattr(self.current(), "voice_key", "kokoro")

    @property
    def keeps(self) -> bool:
        return getattr(self.current(), "keeps", True)

    @property
    def prepares(self) -> bool:
        return getattr(self.current(), "prepares", True)

    def _real(self, eid: str):
        eleven = self._store.eleven()
        return make_engine(eid, self._kokoro_dir, key=eleven["key"], model=eleven["model"])
