"""The object behind the settings routes (SPEC 5b, served by game/server/http.py): GET /api/settings -> view,
POST /api/settings -> change, POST /api/settings_test -> test. Only the host may read or change the DM and Voices
settings: anyone else gets {"host": false} from view and a Refused from change and test.

    SettingsApi(store, is_host, brain, engine, voices, clock=time.monotonic)
        store: game/settings.py Settings; is_host(player) -> bool; brain: game/dm/chosen.py ChosenBrain;
        engine: game/voice/chosen.py ChosenEngine; voices: content/catalog/voices.json (the test line's voice)
    view(player) -> {"host": true, "brain": {"chosen", "providers": [{"id", "name", "model", "address",
                     "key": "set" | "not set", "ready", "suggested"}]}, "voice": {"chosen", "engines": [{"id",
                     "name", "about", "key": "set" | "not set" | null, "ready", "model"?}]}}
    change(player, args) -> the new view     test(player, {"what", "id"}) -> {"ok": true, "seconds"} | {"ok": false,
                                                                                                    "why"}
A whole key never leaves through here: "set" or "not set", and for the host its mask ("shown": the first four and
last four characters, game/settings.py mask) and where it comes from ("from": "typed here" | "the environment").
One test runs at a time: a second while one runs answers
{"ok": false, "why": BUSY} without a call (a test of a paid brain or voice costs money).
"""

import logging
import threading
import time
from collections.abc import Callable

from game.dm import providers
from game.settings import ENGINES, SettingsError, brain_unready, mask, voice_unready
from game.table.errors import BAD_INPUT, NOT_HOST, NOT_YOURS, Refused

log = logging.getLogger("game.settings")

TEST_DEADLINE = 15.0  # seconds a brain's test may take
TEST_SYSTEM = "You answer with one JSON object and nothing else."
TEST_QUESTION = 'Reply with exactly this JSON object: {"ok": true}'
TEST_LINE = "The table is ready, and the story is waiting."
TEST_VOICE = "narrator"
ABOUT = {"kokoro": "free, on this Mac", "elevenlabs": "paid, needs a key", "off": "text only"}
WHY_LIMIT = 300
BUSY = "A test is already running."


class SettingsApi:
    def __init__(self, store, is_host: Callable, brain, engine, voices: dict, clock=time.monotonic):
        self.store = store
        self.is_host = is_host
        self.brain = brain
        self.engine = engine
        self.voices = voices or {}
        self.clock = clock
        self._testing = threading.Lock()

    def view(self, player) -> dict:
        if not self.is_host(player):
            return {"host": False}
        return {"host": True, "brain": self._brain_view(), "voice": self._voice_view()}

    def change(self, player, args) -> dict:
        self._host_only(player)
        try:
            self.store.change(args)
        except SettingsError as why:
            raise Refused(BAD_INPUT, str(why)) from why
        log.info("settings changed: brain %s, voice %s", self.store.brain(), self.store.voice())
        return self.view(player)

    def test(self, player, args) -> dict:
        self._host_only(player)
        if not isinstance(args, dict):
            raise Refused(BAD_INPUT, "The test must be an object: {what, id}.")
        what, wanted = args.get("what"), args.get("id")
        if what not in ("brain", "voice"):
            raise Refused(BAD_INPUT, "What to test: brain or voice.")
        if not self._testing.acquire(blocking=False):
            return {"ok": False, "why": BUSY}
        try:
            return self._test_brain(wanted) if what == "brain" else self._test_voice(wanted)
        finally:
            self._testing.release()

    # ---- the view

    def _brain_view(self) -> dict:
        listed = []
        for pid, spec in providers.PROVIDERS.items():
            found = self.store.provider(pid)
            listed.append(
                {
                    "id": pid,
                    "name": spec.name,
                    "model": found["model"],
                    "address": found["address"],
                    **_key_view(found),
                    "ready": self.store.provider_ready(pid),
                    "suggested": list(spec.suggested),
                }
            )
        return {"chosen": self.store.brain(), "providers": listed}

    def _voice_view(self) -> dict:
        listed = []
        for eid, name in ENGINES.items():
            entry = {"id": eid, "name": name, "about": ABOUT[eid], "key": None, "ready": self.store.voice_ready(eid)}
            if eid == "elevenlabs":
                eleven = self.store.eleven()
                entry.update(_key_view(eleven))
                entry["model"] = eleven["model"]
            listed.append(entry)
        return {"chosen": self.store.voice(), "engines": listed}

    # ---- the tests

    def _test_brain(self, pid) -> dict:
        if pid not in providers.PROVIDERS:
            raise Refused(BAD_INPUT, f"No brain provider {pid!r} ({', '.join(providers.PROVIDERS)}).")
        if not self.store.provider_ready(pid):
            return {"ok": False, "why": brain_unready(pid)}
        began = self.clock()
        try:
            answer = self.brain.asker_for(pid, deadline=TEST_DEADLINE).reply(TEST_SYSTEM, TEST_QUESTION)
        except Exception as error:  # noqa: BLE001 - every failure is told to the host in words
            return _failed("brain", pid, error)
        if not isinstance(answer, dict):
            return {"ok": False, "why": "The answer was not a JSON object."}
        return {"ok": True, "seconds": round(self.clock() - began, 2)}

    def _test_voice(self, eid) -> dict:
        if eid not in ENGINES:
            raise Refused(BAD_INPUT, f"No voice engine {eid!r} ({', '.join(ENGINES)}).")
        if not self.store.voice_ready(eid):
            return {"ok": False, "why": voice_unready(eid)}
        began = self.clock()
        try:
            engine = self.engine.engine_for(eid)
            spec = (self.voices.get(TEST_VOICE) or {}).get(getattr(engine, "voice_key", "kokoro"))
            pcm = engine.synth(TEST_LINE, "", spec or {})
        except Exception as error:  # noqa: BLE001 - every failure is told to the host in words
            return _failed("voice", eid, error)
        if not pcm:
            return {"ok": False, "why": "The engine made no sound."}
        return {"ok": True, "seconds": round(self.clock() - began, 2)}

    def _host_only(self, player) -> None:
        if not self.is_host(player):
            raise Refused(NOT_YOURS, NOT_HOST)


def _failed(what: str, which: str, error: Exception) -> dict:
    log.warning("settings test of the %s %s failed: %s", what, which, error)
    return {"ok": False, "why": (str(error) or type(error).__name__)[:WHY_LIMIT]}


def _key_view(found: dict) -> dict:
    """What the host's view says of a key: set or not, its mask, and where it comes from. Never the key."""
    key = found["key"]
    source = ("typed here" if found.get("typed") else "the environment") if key else ""
    return {"key": "set" if key else "not set", "shown": mask(key), "from": source}
