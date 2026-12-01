"""Kokoro speech (game/voice/kokoro.py) with a fake model: moods, pauses, prosody donors, blends, lazy load.
Never loads the real model and never plays sound. Cases mined from the old tests/test_kokoro.py."""

import threading

import numpy as np
import pytest

from game.voice import kokoro

EXTRA = ("am_adam", "jf_alpha")  # in Kokoro's voices file, not in the graded table
INDEX = {voice: i for i, voice in enumerate([*kokoro.VOICES, *EXTRA])}
TONE = 2400  # samples of speech the fake makes per call (0.1 s)


class FakeModel:
    """Stands in for kokoro_onnx.Kokoro: every voice is a constant vector, every call 0.1 s of a quiet tone."""

    def __init__(self, rate=24000):
        self.rate = rate
        self.calls = []
        self.voices = {v: np.full((510, 1, 256), i, dtype=np.float32) for v, i in INDEX.items()}

    def create(self, text, voice, speed=1.0, lang="en-us"):
        self.calls.append({"text": text, "voice": voice, "speed": speed, "lang": lang})
        return np.full(TONE, 0.1, dtype=np.float32), self.rate


@pytest.fixture
def fake():
    return FakeModel()


@pytest.fixture
def engine(fake, tmp_path):
    return kokoro.KokoroEngine(tmp_path / "m.onnx", tmp_path / "v.bin", loader=lambda m, v: fake)


def spec(voice="bm_fable", speed=1.0, lang="en-gb"):
    return {"voice": voice, "lang": lang, "speed": speed}


def frames(pcm):
    return np.frombuffer(pcm, dtype="<i2")


def test_the_table_has_the_27_english_voices():
    assert len(kokoro.VOICES) == 27
    assert "am_adam" not in kokoro.VOICES
    assert kokoro.VOICES["bm_george"].band == "old"
    assert sum(1 for v in kokoro.VOICES if v[1] == "m") == 12


def test_the_mood_sets_pace_and_punctuation(engine, fake):
    line = "Run. They are here, all of them."
    engine.synth(line, "roaring, frantic, fast", spec())
    engine.synth(line, "hushed, dreadful, slow", spec())
    engine.synth(line, "plain", spec())
    shout, hush, plain = fake.calls
    assert shout["speed"] == pytest.approx(1.18)
    assert shout["text"] == "Run! They are here, all of them!"
    assert hush["speed"] == pytest.approx(0.85)
    assert hush["text"] == "Run. They are here… all of them."
    assert plain["speed"] == 1.0
    assert plain["text"] == line


def test_speed_is_clamped_and_an_ellipsis_stays(engine, fake):
    engine.synth("Wait...", "frantic", spec(speed=2.0))
    assert fake.calls[-1]["speed"] == 2.0
    assert fake.calls[-1]["text"] == "Wait..."


def test_without_a_mood_the_sound_tag_picks_it():
    assert kokoro.mood_for("", "<whispers> Not here.").pace == 0.85
    assert kokoro.mood_for("", "Not here.") is None


def test_the_spec_speed_and_lang_reach_the_model(engine, fake):
    engine.synth("Hello.", "", spec(voice="af_heart", speed=1.1, lang="en-us"))
    assert fake.calls[-1]["speed"] == pytest.approx(1.1)
    assert fake.calls[-1]["lang"] == "en-us"


def test_pause_tags_become_silence(engine, fake):
    a = frames(engine.synth("<laugh> Well. <short pause> Well, well. <long pause>", "", spec(voice="af_heart")))
    assert [c["text"] for c in fake.calls] == ["Well.", "Well, well."]  # tags never reach the model
    assert len(a) == TONE + int(0.4 * 24000) + TONE + int(0.9 * 24000)
    assert a[:TONE].all()
    assert not a[TONE : TONE + 9600].any()


def test_a_leading_pause_is_silence_first(engine):
    lead = frames(engine.synth("<short pause> Slowly.", "", spec()))
    assert len(lead) == 9600 + TONE
    assert not lead[:9600].any()


def test_nothing_to_say_is_a_quarter_second_of_silence(engine, fake):
    pcm = engine.synth("<short pause>", "", spec())
    assert len(pcm) == 24000 // 4 * 2
    assert not any(pcm)
    assert fake.calls == []


def test_a_mood_lends_only_the_donors_prosody(engine, fake):
    engine.synth("Hello.", "hushed", spec(voice="bm_fable"))  # male: am_onyx
    v = fake.calls[-1]["voice"]
    assert (v[..., :128] == INDEX["bm_fable"]).all()  # timbre kept
    assert v[0, 0, 200] == pytest.approx(0.7 * INDEX["bm_fable"] + 0.3 * INDEX["am_onyx"])
    engine.synth("Hello.", "hushed", spec(voice="bf_emma"))  # female: af_nicole
    assert fake.calls[-1]["voice"][0, 0, 200] == pytest.approx(0.7 * INDEX["bf_emma"] + 0.3 * INDEX["af_nicole"])


def test_no_blend_keeps_the_voice_as_it_is(fake, tmp_path):
    plain = kokoro.KokoroEngine(tmp_path / "m", tmp_path / "v", loader=lambda m, v: fake, blend=0)
    plain.synth("Hello.", "hushed", spec(voice="bm_fable"))
    assert (fake.calls[-1]["voice"] == INDEX["bm_fable"]).all()


def test_a_blend_is_the_mean_of_two_voices(engine, fake):
    engine.synth("Hello.", "", spec(voice="bm_fable+bm_daniel"))
    v = fake.calls[-1]["voice"]
    assert (v == (INDEX["bm_fable"] + INDEX["bm_daniel"]) / 2).all()


def test_the_model_loads_once_and_only_when_needed(fake, tmp_path):
    loads = []

    def loader(model_path, voices_path):
        loads.append((model_path, voices_path))
        return fake

    lazy = kokoro.KokoroEngine(tmp_path / "m.onnx", tmp_path / "v.bin", loader=loader)
    assert loads == []
    threads = [threading.Thread(target=lazy.synth, args=("Hi.", "", spec())) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert loads == [(tmp_path / "m.onnx", tmp_path / "v.bin")]
    lazy.warm()
    assert len(loads) == 1


def test_a_wrong_sample_rate_is_an_error(tmp_path):
    odd = kokoro.KokoroEngine(tmp_path / "m", tmp_path / "v", loader=lambda m, v: FakeModel(rate=22050))
    with pytest.raises(ValueError, match="sample rate"):
        odd.synth("Hello.", "", spec())


def test_a_voice_the_voices_file_lacks_is_an_error(engine, fake):
    with pytest.raises(ValueError, match="Kokoro has no voice 'nobody'"):
        engine.synth("Hello.", "", spec(voice="bm_fable+nobody"))
    with pytest.raises(ValueError, match="Kokoro has no voice ''"):
        engine.synth("Hello.", "", spec(voice=""))
    assert fake.calls == []


@pytest.mark.parametrize("voice", EXTRA)
def test_any_voice_of_the_voices_file_speaks_not_only_the_table(engine, fake, voice):
    engine.synth("Hello.", "", spec(voice=voice))
    assert (fake.calls[-1]["voice"] == INDEX[voice]).all()


def test_a_blend_of_three_with_spaces_is_their_mean(engine, fake):
    engine.synth("Hello.", "", spec(voice="bm_fable + bm_daniel+am_adam"))
    mean = (INDEX["bm_fable"] + INDEX["bm_daniel"] + INDEX["am_adam"]) / 3
    assert fake.calls[-1]["voice"] == pytest.approx(np.full((510, 1, 256), mean))


def test_bases_split_a_blend_like_the_content_check():
    assert kokoro.bases("bm_fable") == ["bm_fable"]
    assert kokoro.bases(" bm_fable + bm_daniel ") == ["bm_fable", "bm_daniel"]
    assert kokoro.bases("a+") == ["a"]
    assert kokoro.bases("") == [""]


def test_ready_needs_both_files(tmp_path):
    engine = kokoro.KokoroEngine(tmp_path / "kokoro-v1.0.onnx", tmp_path / "voices-v1.0.bin")
    assert engine.problems() == [
        f"Kokoro model file missing: {tmp_path / 'kokoro-v1.0.onnx'}",
        f"Kokoro voices file missing: {tmp_path / 'voices-v1.0.bin'}",
    ]
    (tmp_path / "kokoro-v1.0.onnx").write_bytes(b"x")
    (tmp_path / "voices-v1.0.bin").write_bytes(b"x")
    assert engine.problems() == []
