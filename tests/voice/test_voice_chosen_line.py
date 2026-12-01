"""One spoken line, one engine: a switch of engine while a long line is voiced clip by clip never mixes two engines in
that line; and a kept clip is kept by the engine's model too, so after a change of ElevenLabs model the old model's
clips are not played (game/voice/speaker.py, kept.py, elevenlabs.py). Fake engines and a fake fetch; no network."""

import threading

from game.settings import Settings
from game.voice import elevenlabs
from game.voice.chosen import ChosenEngine
from game.voice.kept import Kept
from game.voice.speaker import Speaker
from tests.voice.test_speaker_clips import LONG
from tests.voice.test_voice_chosen import VOICES, Fake


class HeldFake(Fake):
    """Holds its first clip until the test lets it go."""

    def __init__(self, name, seconds):
        super().__init__(name, seconds)
        self.started = threading.Event()
        self.gate = threading.Event()

    def synth(self, text, mood, spec):
        self.started.set()
        self.gate.wait(5)
        return super().synth(text, mood, spec)


def test_a_switch_in_the_middle_of_a_long_line_never_mixes_two_engines(tmp_path):
    store = Settings(tmp_path / "data", env={"ELEVENLABS_API_KEY": "test-key"}, kokoro_ready=lambda: True)
    fakes = {"kokoro": HeldFake("kokoro", 0.2), "elevenlabs": Fake("elevenlabs", 0.3)}
    voices = Speaker(ChosenEngine(store, make=fakes.__getitem__), VOICES, tmp_path / "saves")
    rels = voices.submit_clips("g1", 1, "narrator", LONG)
    assert len(rels) == 2
    assert fakes["kokoro"].started.wait(5)
    store.change({"voice": {"chosen": "elevenlabs"}})
    fakes["kokoro"].gate.set()
    assert all(voices.wait(rel, 5) for rel in rels)
    after = voices.submit("g1", 2, "narrator", "Next line.")
    assert voices.wait(after, 5)
    voices.close(5)
    assert len(fakes["kokoro"].calls) == 2  # both clips of the line
    assert [text for text, _ in fakes["elevenlabs"].calls] == ["Next line."]  # the change holds from the next line


class Fetch:
    def __init__(self):
        self.models = []

    def __call__(self, url, body, headers, timeout):
        self.models.append(body["model_id"])
        return bytes(4800)


def voice_once(engine, tmp_path, kept, game):
    speaker = Speaker(engine, VOICES, tmp_path / "saves", kept=kept)
    assert speaker.wait(speaker.submit(game, 1, "narrator", "Morning in Thimblewick."), 5)
    speaker.close(5)


def test_a_kept_clip_of_one_elevenlabs_model_is_never_played_for_another(tmp_path):
    kept = Kept(tmp_path / "kept")
    fetch = Fetch()
    default = elevenlabs.ElevenLabsEngine("test-key", fetch=fetch)
    other = elevenlabs.ElevenLabsEngine("test-key", model="eleven_multilingual_v2", fetch=fetch)
    voice_once(default, tmp_path, kept, "g1")
    voice_once(other, tmp_path, kept, "g2")
    voice_once(default, tmp_path, kept, "g3")
    assert fetch.models == [elevenlabs.MODEL, "eleven_multilingual_v2"]


def test_the_default_model_keeps_its_old_key_so_paid_clips_still_play():
    from game.voice.kept import engine_tag

    assert engine_tag(elevenlabs.ElevenLabsEngine("test-key")) == "elevenlabs"
    assert engine_tag(elevenlabs.ElevenLabsEngine("test-key", model="eleven_x")) == "elevenlabs:eleven_x"
    assert engine_tag(Fake("kokoro", 0.1)) == "kokoro"
