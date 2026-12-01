"""The voice worker (game/voice/speaker.py): one thread, lines in submit order, files under an injected saves root
(SPEC section 9: saves/<game>/audio/<seq>.wav).
Fake engines only; nothing loads a model or plays sound."""

import logging
import threading

import pytest

from game.voice import audio, speaker
from game.voice.speaker import Speaker

VOICES = {
    "narrator": {"kokoro": {"voice": "bm_george", "lang": "en-gb", "speed": 0.86}},
    "nib": {"kokoro": {"voice": "bm_daniel", "lang": "en-gb", "speed": 1.08}},
    "gorp": {"kokoro": {"voice": "am_liam", "lang": "en-gb", "speed": 0.5}},
}


class Recorder:
    """Voices every line as 0.1 s of silence per word and remembers what it was asked."""

    def __init__(self):
        self.calls = []
        self.warmed = 0

    def warm(self):
        self.warmed += 1

    def synth(self, text, mood, spec):
        self.calls.append((text, mood, spec))
        if "boom" in text:
            raise RuntimeError("the model fell over")
        return audio.silence(0.1 * len(text.split()))


class Gated(Recorder):
    """Holds each line until the test lets it go."""

    def __init__(self):
        super().__init__()
        self.gate = threading.Event()
        self.started = threading.Event()

    def synth(self, text, mood, spec):
        self.started.set()
        self.gate.wait(5)
        return super().synth(text, mood, spec)


@pytest.fixture
def recorder():
    return Recorder()


@pytest.fixture
def make(tmp_path):
    made = []

    def build(engine, root=tmp_path):
        s = Speaker(engine, VOICES, root)
        made.append(s)
        return s

    yield build
    for s in made:
        s.close()


def test_submit_answers_at_once_with_the_relative_path(make, tmp_path):
    engine = Gated()
    s = make(engine)
    assert s.submit("g-1", 7, "nib", "Unhand that crust!", "squeaky") == "g-1/7.wav"
    assert s.ms("g-1/7.wav") is None  # not made yet
    engine.gate.set()
    wav = s.wait("g-1/7.wav", 5)
    assert wav == (tmp_path / "g-1" / "audio" / "7.wav").read_bytes()
    assert audio.wav_ms(wav) == 300


def test_a_line_lands_in_the_audio_folder_of_its_game_beside_the_save(make, recorder, tmp_path):
    s = make(recorder)
    (tmp_path / "g-1.json").write_text("{}")  # the save of the game (game/state/store.py)
    rel = s.submit("g-1", 7, "nib", "Hi.", "")
    assert s.wait(rel, 5)
    assert rel == "g-1/7.wav"  # the URL tail: /audio/g-1/7.wav
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*") if p.is_file()) == [
        "g-1.json",
        "g-1/audio/7.wav",
    ]


def test_lines_are_voiced_in_submit_order_with_their_spec(make, recorder):
    s = make(recorder)
    for seq, text in enumerate(["One.", "Two two.", "Three three three."]):
        s.submit("g", seq, "nib", text, "plain")
    assert s.wait("g/2.wav", 5)
    assert [c[0] for c in recorder.calls] == ["One.", "Two two.", "Three three three."]
    assert recorder.calls[0][2] == VOICES["nib"]["kokoro"]
    assert recorder.warmed == 1


def test_ms_is_the_real_length_once_made(make, recorder):
    s = make(recorder)
    rel = s.submit("g", 1, "nib", "Four words right here.", "")
    s.wait(rel, 5)
    assert s.ms(rel) == 400


def test_a_failed_line_logs_one_error_and_the_next_still_plays(make, recorder, caplog):
    s = make(recorder)
    with caplog.at_level(logging.ERROR, logger="game.voice"):
        bad = s.submit("g", 1, "nib", "Then boom.", "")
        good = s.submit("g", 2, "nib", "Still here.", "")
        assert s.wait(good, 5)
    assert s.wait(bad, 1) is None
    assert s.ms(bad) is None
    errors = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert len(errors) == 1
    assert "g/1.wav" in errors[0].getMessage()


def test_wait_gives_up_after_the_timeout(make):
    engine = Gated()
    s = make(engine)
    rel = s.submit("g", 1, "nib", "Slow.", "")
    assert s.wait(rel, 0.05) is None
    engine.gate.set()
    assert s.wait(rel, 5)


def test_drop_stops_the_queued_lines_of_that_game_only(make):
    engine = Gated()
    s = make(engine)
    first = s.submit("a", 1, "nib", "Busy now.", "")
    assert engine.started.wait(5)
    queued = [s.submit("a", 2, "nib", "Skipped one.", ""), s.submit("a", 3, "nib", "Skipped two.", "")]
    other = s.submit("b", 1, "gorp", "Other game.", "")
    assert s.drop("a") == 2
    assert all(s.wait(rel, 0.5) is None for rel in queued)
    engine.gate.set()
    assert s.wait(first, 5)  # the line in hand finishes
    assert s.wait(other, 5)
    assert [c[0] for c in engine.calls] == ["Busy now.", "Other game."]


def test_lines_after_a_drop_are_voiced_again(make, recorder):
    s = make(recorder)
    s.drop("g")
    assert s.wait(s.submit("g", 9, "nib", "Back again.", ""), 5)


def test_the_narrator_never_whispers(make, recorder):
    s = make(recorder)
    s.wait(s.submit("g", 1, "narrator", "<whispers> The well is deep.", "hushed"), 5)
    assert recorder.calls[-1][:2] == ("The well is deep.", "low")


def test_a_character_whispers_at_most_once_in_twelve_lines(make, recorder):
    s = make(recorder)
    s.submit("g", 1, "nib", "<whispers> Psst.", "hushed")
    s.submit("g", 5, "nib", "<whispers> Psst again.", "hushed")
    s.wait(s.submit("g", 13, "nib", "<whispers> Now I may.", "hushed"), 5)
    assert [c[:2] for c in recorder.calls] == [
        ("<whispers> Psst.", "hushed"),
        ("Psst again.", "low"),
        ("<whispers> Now I may.", "hushed"),
    ]


def test_stage_directions_never_reach_the_engine(make, recorder):
    s = make(recorder)
    s.wait(s.submit("g", 1, "nib", "Oi! <quiets himself> Sit. <short pause>", ""), 5)
    assert recorder.calls[-1][0] == "Oi! Sit."


def test_a_voice_not_in_the_catalogue_plays_as_text(make, recorder, caplog):
    s = make(recorder)
    with caplog.at_level(logging.ERROR, logger="game.voice"):
        assert s.submit("g", 1, "scratch", "I am made up.", "") is None
        assert s.submit("g", 2, "", "No voice at all.", "") is None
    assert len([r for r in caplog.records if r.levelno == logging.ERROR]) == 2
    assert recorder.calls == []


@pytest.mark.parametrize("game, seq", [("../up", 1), ("a/b", 1), ("", 1), ("g", -1), ("g", "1")])
def test_unsafe_game_ids_and_seqs_are_refused(make, recorder, game, seq):
    s = make(recorder)
    with pytest.raises(ValueError):
        s.submit(game, seq, "nib", "Hi.", "")


@pytest.mark.parametrize("rel", ["../x.wav", "g/1.mp3", "g/../1.wav", "/etc/1.wav", "g/x.wav", "nothing"])
def test_waiting_on_a_bad_path_answers_none(make, recorder, rel):
    s = make(recorder)
    assert s.wait(rel, 0.01) is None
    assert s.ms(rel) is None


def test_files_made_before_a_restart_are_still_served(make, recorder, tmp_path):
    first = make(recorder)
    rel = first.submit("g", 4, "nib", "Made before.", "")
    wav = first.wait(rel, 5)
    again = make(Recorder())
    assert again.wait(rel, 0.01) == wav
    assert again.ms(rel) == 200


def test_estimate_counts_the_spoken_letters_and_the_pauses(make, recorder):
    s = make(recorder)
    rate = speaker.CHARS_PER_SECOND
    assert s.estimate_ms("Hello there.") == round(len("Hello there.") / rate * 1000)
    with_pause = s.estimate_ms("Hello. <short pause> There. <laugh>")
    assert with_pause == round(len("Hello. There.") / rate * 1000 + 400)
    assert s.estimate_ms("<sigh>") == 250  # never less than the quarter second a line takes
    slow = s.estimate_ms("Hello there.", "gorp")  # speed 0.5: twice as long
    assert slow == round(len("Hello there.") / rate / 0.5 * 1000)


def test_an_engine_that_will_not_load_fails_its_lines_but_not_the_worker(make, caplog):
    class Unloadable(Recorder):
        def warm(self):
            raise FileNotFoundError("kokoro-v1.0.onnx")

        def synth(self, text, mood, spec):
            raise FileNotFoundError("kokoro-v1.0.onnx")

    with caplog.at_level(logging.ERROR, logger="game.voice"):
        s = make(Unloadable())
        rels = [s.submit("g", 1, "nib", "One.", ""), s.submit("g", 2, "nib", "Two.", "")]
        assert [s.wait(rel, 5) for rel in rels] == [None, None]
    messages = [r.getMessage() for r in caplog.records]
    assert len(messages) == 3
    assert "did not load" in messages[0]


def test_close_voices_what_is_queued_then_stops(tmp_path, recorder):
    s = Speaker(recorder, VOICES, tmp_path)
    rel = s.submit("g", 1, "nib", "Last words.", "")
    s.close()
    assert (tmp_path / "g" / "audio" / "1.wav").exists()
    assert s.wait(rel, 0.01)


def test_each_line_logs_its_wait_in_the_queue_its_making_and_its_length_against_the_estimate(tmp_path, caplog):
    caplog.set_level(logging.INFO, logger="game.voice")
    voices = Speaker(Recorder(), VOICES, tmp_path)
    rel = voices.submit("g1", 3, "nib", "one two three four", "")
    assert voices.wait(rel, 5) is not None
    voices.close(5)
    found = [r.getMessage() for r in caplog.records if r.getMessage().startswith("voice g1/3.wav")]
    assert found and "queued" in found[0] and "made in" in found[0] and "estimate" in found[0]
