"""ChosenEngine (game/voice/chosen.py): the speaker voices each line on the engine the settings name now; a change
holds from the next line; a kept clip of one engine is never played on another."""

from game.settings import Settings
from game.voice import audio
from game.voice.chosen import ChosenEngine
from game.voice.kept import Kept
from game.voice.speaker import Speaker

VOICES = {
    "narrator": {
        "kokoro": {"voice": "bm_george", "lang": "en-gb", "speed": 0.86},
        "elevenlabs": {"id": "LvmvHEBEmMJBJw9UuhwO", "name": "Eldrin", "speed": 0.9},
    }
}


class Fake:
    """An engine that says which engine it is by the length of its silence."""

    def __init__(self, name, seconds, voice_key=None):
        self.name = name
        self.voice_key = voice_key or name
        self.seconds = seconds
        self.calls = []
        self.warmed = 0

    def warm(self):
        self.warmed += 1

    def synth(self, text, mood, spec):
        self.calls.append((text, spec))
        return audio.silence(self.seconds)


def setup(tmp_path, env=None):
    store = Settings(tmp_path / "data", env=env or {"ELEVENLABS_API_KEY": "test-key"}, kokoro_ready=lambda: True)
    fakes = {
        "kokoro": Fake("kokoro", 0.2),
        "elevenlabs": Fake("elevenlabs", 0.3),
        "off": Fake("silent", 0.25, "kokoro"),
    }
    return store, fakes, ChosenEngine(store, make=fakes.__getitem__)


def test_the_engine_follows_a_change_at_the_next_line(tmp_path):
    store, fakes, engine = setup(tmp_path)
    assert engine.current() is fakes["kokoro"] and engine.name == "kokoro"
    store.change({"voice": {"chosen": "elevenlabs"}})
    assert engine.current() is fakes["elevenlabs"]
    assert (engine.name, engine.voice_key) == ("elevenlabs", "elevenlabs")
    assert len(engine.synth("Hello.", "", {"id": "x"})) == len(audio.silence(0.3))


def test_warm_warms_the_engine_chosen_now(tmp_path):
    store, fakes, engine = setup(tmp_path)
    engine.warm()
    assert fakes["kokoro"].warmed == 1 and fakes["elevenlabs"].warmed == 0


def test_an_engine_is_made_once_and_kept_for_a_switch_back(tmp_path):
    store = Settings(tmp_path / "data", env={"ELEVENLABS_API_KEY": "test-key"}, kokoro_ready=lambda: True)
    made = []

    def make(eid):
        made.append(eid)
        return Fake(eid, 0.2)

    engine = ChosenEngine(store, make=make)
    engine.current()
    store.change({"voice": {"chosen": "off"}})
    engine.current()
    store.change({"voice": {"chosen": "kokoro"}})
    engine.current()
    assert made == ["kokoro", "off"]


def test_the_elevenlabs_engine_is_made_again_when_its_key_or_model_changes(tmp_path):
    store = Settings(tmp_path / "data", env={"ELEVENLABS_API_KEY": "test-key"}, kokoro_ready=lambda: True)
    made = []

    def make(eid):
        made.append((eid, store.eleven()["key"]))
        return Fake(eid, 0.2)

    engine = ChosenEngine(store, make=make)
    store.change({"voice": {"chosen": "elevenlabs"}})
    engine.current()
    store.change({"voice": {"key": "test-other"}})
    engine.current()
    assert made == [("elevenlabs", "test-key"), ("elevenlabs", "test-other")]


def test_the_speaker_voices_each_line_with_the_spec_of_the_engine_chosen_then(tmp_path):
    store, fakes, engine = setup(tmp_path)
    voices = Speaker(engine, VOICES, tmp_path / "saves")
    first = voices.submit("g1", 1, "narrator", "One.")
    assert voices.wait(first, 5)
    store.change({"voice": {"chosen": "elevenlabs"}})
    second = voices.submit("g1", 2, "narrator", "Two.")
    assert voices.wait(second, 5)
    voices.close(5)
    assert fakes["kokoro"].calls == [("One.", VOICES["narrator"]["kokoro"])]
    assert fakes["elevenlabs"].calls == [("Two.", VOICES["narrator"]["elevenlabs"])]
    assert (voices.ms(first), voices.ms(second)) == (200, 300)


def test_a_line_whose_voice_has_nothing_for_the_engine_plays_as_text(tmp_path):
    store, fakes, engine = setup(tmp_path)
    store.change({"voice": {"chosen": "elevenlabs"}})
    only_kokoro = {"nib": {"kokoro": {"voice": "bm_daniel"}}}
    voices = Speaker(engine, only_kokoro, tmp_path / "saves")
    rel = voices.submit("g1", 1, "nib", "Mine.")
    assert rel is not None and voices.wait(rel, 5) is None
    voices.close(5)
    assert fakes["elevenlabs"].calls == []


def test_a_kept_clip_of_one_engine_is_never_played_on_another(tmp_path):
    store, fakes, engine = setup(tmp_path)
    kept = Kept(tmp_path / "kept")
    one = Speaker(engine, VOICES, tmp_path / "saves", kept=kept)
    rel = one.submit("g1", 1, "narrator", "Morning in Thimblewick.")
    assert one.wait(rel, 5) and one.ms(rel) == 200
    one.close(5)
    store.change({"voice": {"chosen": "elevenlabs"}})
    two = Speaker(engine, VOICES, tmp_path / "saves", kept=kept)
    rel = two.submit("g2", 1, "narrator", "Morning in Thimblewick.")
    assert two.wait(rel, 5) and two.ms(rel) == 300
    two.close(5)
    assert len(fakes["kokoro"].calls) == 1 and len(fakes["elevenlabs"].calls) == 1


def test_the_silent_engine_keeps_no_clips_and_only_kokoro_prepares_fixed_lines(tmp_path):
    store, fakes, engine = setup(tmp_path)
    fakes["off"].keeps = False
    fakes["elevenlabs"].prepares = False
    kept_root = tmp_path / "kept"
    store.change({"voice": {"chosen": "off"}})
    quiet = Speaker(engine, VOICES, tmp_path / "saves", kept=Kept(kept_root))
    assert quiet.wait(quiet.submit("g1", 1, "narrator", "Shh."), 5)
    quiet.close(5)
    assert not kept_root.exists()
    store.change({"voice": {"chosen": "elevenlabs"}})
    paid = Speaker(engine, VOICES, tmp_path / "saves", kept=Kept(kept_root))
    paid.prepare([("narrator", "The prologue.", "")])
    after = paid.submit("g2", 1, "narrator", "A line.")  # queued behind the idle turn
    assert paid.wait(after, 5)
    paid.close(5)
    assert [text for text, _ in fakes["elevenlabs"].calls] == ["A line."]
