"""SettingsApi (game/settings_api.py), the object behind GET/POST /api/settings and POST /api/settings_test (SPEC
5b): the host only; the view never holds a key; a change is checked; a test answers ok with the time, or why not."""

import json
import threading

import pytest

from game.dm.chosen import ChosenBrain
from game.dm.providers.base import BrainError
from game.settings import Settings
from game.settings_api import SettingsApi
from game.table.errors import Refused
from game.voice import audio
from game.voice.chosen import ChosenEngine

ENV = {"ZAI_API_KEY": "test-zai-secret", "ELEVENLABS_API_KEY": "test-eleven-secret"}
VOICES = {"narrator": {"kokoro": {"voice": "bm_george"}, "elevenlabs": {"id": "LvmvHEBEmMJBJw9UuhwO"}}}


class Asker:
    def __init__(self, answer):
        self.answer = answer
        self.asked = []

    def reply(self, system, user):
        self.asked.append((system, user))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


class Clock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        self.now += 0.75
        return self.now


class FakeVoice:
    name = "kokoro"
    voice_key = "kokoro"

    def __init__(self, fail=None):
        self.fail = fail
        self.lines = []

    def warm(self):
        return None

    def synth(self, text, mood, spec):
        self.lines.append((text, spec))
        if self.fail:
            raise self.fail
        return audio.silence(0.5)


@pytest.fixture
def parts(tmp_path):
    store = Settings(tmp_path / "data", env=ENV, kokoro_ready=lambda: True)
    asked = {}

    def make(pid, key, model, address, deadline=None):
        asked["made"] = (pid, model, deadline)
        return asked.get("asker", Asker({"ok": True}))

    voices = {}

    def engine_of(eid):
        return voices.setdefault(eid, FakeVoice())

    brain = ChosenBrain(store, make=make)
    engine = ChosenEngine(store, make=engine_of)
    api = SettingsApi(store, lambda player: player == "host", brain, engine, VOICES, clock=Clock())
    return api, store, asked, voices


def test_anyone_but_the_host_sees_only_that_they_are_not(parts):
    api = parts[0]
    assert api.view("guest") == {"host": False}
    with pytest.raises(Refused) as refused:
        api.change("guest", {"voice": {"chosen": "off"}})
    assert refused.value.status == 403 and refused.value.reason == "Only the host can do that."
    with pytest.raises(Refused):
        api.test("guest", {"what": "brain", "id": "glm"})


def test_the_hosts_view_has_every_provider_and_engine(parts):
    view = parts[0].view("host")
    assert view["host"] is True
    assert view["brain"]["chosen"] == "glm"
    ids = [p["id"] for p in view["brain"]["providers"]]
    assert ids == ["glm", "claude", "openai", "gemini", "custom"]
    glm = view["brain"]["providers"][0]
    assert glm == {**glm, "name": "GLM (Z.AI)", "model": "glm-5.3", "address": "", "key": "set", "ready": True}
    claude = view["brain"]["providers"][1]
    assert (claude["key"], claude["ready"]) == ("not set", False)
    assert "claude-haiku-5-5" in claude["suggested"]
    assert view["voice"]["chosen"] == "kokoro"
    engines = {e["id"]: e for e in view["voice"]["engines"]}
    assert list(engines) == ["kokoro", "elevenlabs", "off"]
    assert engines["elevenlabs"]["key"] == "set" and engines["elevenlabs"]["ready"] is True
    assert engines["kokoro"]["key"] is None and engines["off"]["ready"] is True


def test_the_view_never_holds_a_key_typed_or_from_the_environment(parts):
    api = parts[0]
    view = api.change("host", {"brain": {"provider": {"id": "claude", "key": "test-claude-secret"}}})
    text = json.dumps(view)
    for secret in ("test-claude-secret", "test-zai-secret", "test-eleven-secret"):
        assert secret not in text
    assert view["brain"]["providers"][1]["key"] == "set"


def test_a_change_answers_the_new_view(parts):
    api, store = parts[0], parts[1]
    view = api.change("host", {"voice": {"chosen": "off"}, "brain": {"provider": {"id": "glm", "model": "glm-x"}}})
    assert view["voice"]["chosen"] == "off" and store.voice() == "off"
    assert view["brain"]["providers"][0]["model"] == "glm-x"


def test_a_change_that_does_not_hold_is_refused_with_why(parts):
    api = parts[0]
    with pytest.raises(Refused) as refused:
        api.change("host", {"brain": {"chosen": "claude"}})
    assert refused.value.status == 400
    assert "not set up" in refused.value.reason
    with pytest.raises(Refused, match="must be an object"):
        api.change("host", ["voice"])


def test_testing_a_brain_asks_one_tiny_question_with_a_short_deadline(parts):
    api, _, asked, _ = parts
    assert api.test("host", {"what": "brain", "id": "glm"}) == {"ok": True, "seconds": 0.75}
    pid, model, deadline = asked["made"]
    assert (pid, model) == ("glm", "glm-5.3") and deadline <= 20


def test_testing_a_brain_that_fails_says_why(parts):
    api, _, asked, _ = parts
    asked["asker"] = Asker(BrainError("brain call failed: HTTP Error 401: Unauthorized"))
    answer = api.test("host", {"what": "brain", "id": "glm"})
    assert answer == {"ok": False, "why": "brain call failed: HTTP Error 401: Unauthorized"}


def test_testing_a_brain_that_is_not_set_up_says_so_without_a_call(parts):
    api, _, asked, _ = parts
    assert api.test("host", {"what": "brain", "id": "claude"}) == {
        "ok": False,
        "why": "Claude (Anthropic) is not set up: no API key.",
    }
    assert "made" not in asked


def test_testing_a_voice_makes_one_short_line_on_that_engine(parts):
    api, _, _, voices = parts
    assert api.test("host", {"what": "voice", "id": "elevenlabs"}) == {"ok": True, "seconds": 0.75}
    text, spec = voices["elevenlabs"].lines[0]
    assert text and spec == VOICES["narrator"]["kokoro"]  # FakeVoice's voice_key is kokoro


def test_testing_a_voice_that_fails_says_why(parts):
    api, _, _, voices = parts
    voices["kokoro"] = FakeVoice(fail=RuntimeError("the model fell over"))
    assert api.test("host", {"what": "voice", "id": "kokoro"}) == {"ok": False, "why": "the model fell over"}


@pytest.mark.parametrize(
    "args, why",
    [
        ({"what": "music", "id": "glm"}, "brain or voice"),
        ({"what": "brain", "id": "palm"}, "No brain provider"),
        ({"what": "voice", "id": "piper"}, "No voice engine"),
        ("brain", "must be an object"),
    ],
)
def test_a_bad_test_is_refused(parts, args, why):
    with pytest.raises(Refused, match=why):
        parts[0].test("host", args)


class Held(Asker):
    """A brain that answers only when the test lets it go."""

    def __init__(self):
        super().__init__({"ok": True})
        self.started = threading.Event()
        self.gate = threading.Event()

    def reply(self, system, user):
        self.started.set()
        self.gate.wait(5)
        return super().reply(system, user)


def test_one_test_at_a_time_a_second_is_refused_while_the_first_runs(parts):
    api, _, asked, voices = parts
    held = asked["asker"] = Held()
    answers = []
    first = threading.Thread(target=lambda: answers.append(api.test("host", {"what": "brain", "id": "glm"})))
    first.start()
    assert held.started.wait(5)
    busy = {"ok": False, "why": "A test is already running."}
    assert api.test("host", {"what": "brain", "id": "glm"}) == busy
    assert api.test("host", {"what": "voice", "id": "kokoro"}) == busy
    held.gate.set()
    first.join(5)
    assert answers == [{"ok": True, "seconds": 0.75}]
    assert len(held.asked) == 1 and "kokoro" not in voices
    assert api.test("host", {"what": "brain", "id": "glm"})["ok"] is True  # free again once it ends


def test_a_refused_or_failed_test_frees_the_next_one(parts):
    api, _, asked, _ = parts
    with pytest.raises(Refused):
        api.test("host", {"what": "brain", "id": "palm"})
    asked["asker"] = Asker(BrainError("brain call failed: boom"))
    assert api.test("host", {"what": "brain", "id": "glm"})["ok"] is False
    asked["asker"] = Asker({"ok": True})
    assert api.test("host", {"what": "brain", "id": "glm"})["ok"] is True
