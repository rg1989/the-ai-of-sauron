"""Speech to text (game/voice/stt.py): Parakeet first where it runs, then Groq's free Whisper when its key is set.
Both engines are mocked; no test loads a model or calls a network. Cases mined from the old tests/test_stt.py."""

import io
import json

import pytest

from game.voice import stt


class Sent:
    """Stands in for urllib.request.urlopen and keeps the requests."""

    def __init__(self, reply):
        self.reply = reply
        self.requests = []

    def __call__(self, req, timeout=0):
        self.requests.append((req, timeout))
        return io.BytesIO(json.dumps(self.reply).encode())


class Model:
    def __init__(self, words=" local words "):
        self.words = words
        self.paths = []

    def transcribe(self, path):
        self.paths.append(path)
        assert path.read_bytes() == b"RIFF...."
        return type("Result", (), {"text": self.words})()


@pytest.fixture
def no_network(monkeypatch):
    monkeypatch.setattr(stt.urllib.request, "urlopen", lambda *a, **k: pytest.fail("no network in this test"))


@pytest.fixture
def no_parakeet(monkeypatch):
    def gone():
        raise ImportError("parakeet_mlx needs Apple silicon")

    monkeypatch.setattr(stt, "_load_parakeet", gone)
    monkeypatch.setattr(stt, "_ffmpeg", lambda: "/usr/bin/ffmpeg")


@pytest.fixture
def parakeet(monkeypatch):
    model = Model()
    monkeypatch.setattr(stt, "_load_parakeet", lambda: model)
    monkeypatch.setattr(stt, "_ffmpeg", lambda: "/usr/bin/ffmpeg")
    return model


def test_parakeet_comes_first_where_it_runs(parakeet, no_network):
    assert stt.transcribe(b"RIFF....", ".webm", "Nib", groq_key="gsk_test") == ("local words", "parakeet")
    [path] = parakeet.paths
    assert path.suffix == ".webm"
    assert not path.exists()  # the temp file is gone


def test_groq_hears_it_with_the_names_in_the_prompt(monkeypatch, no_parakeet):
    sent = Sent({"text": " I cast Fire Bolt at the owlbear. "})
    monkeypatch.setattr(stt.urllib.request, "urlopen", sent)
    text = stt.transcribe(b"RIFF....", ".webm", "Roman, Nina, Granny Bramblewick", groq_key="gsk_test")
    assert text == ("I cast Fire Bolt at the owlbear.", "groq")
    [(req, timeout)] = sent.requests
    assert req.full_url == stt.GROQ_URL
    assert timeout == 30
    assert req.get_header("Authorization") == "Bearer gsk_test"
    assert req.get_header("User-agent") == "ai-dm"  # Cloudflare refuses Python's own
    body = req.data.decode("latin-1")
    assert 'name="model"\r\n\r\nwhisper-large-v3-turbo' in body
    assert "Names: Roman, Nina, Granny Bramblewick." in body
    assert 'filename="speech.webm"' in body
    assert "Content-Type: audio/webm" in body
    assert "RIFF...." in body


def test_groq_key_comes_from_the_environment(monkeypatch, no_parakeet):
    sent = Sent({"text": "from env"})
    monkeypatch.setattr(stt.urllib.request, "urlopen", sent)
    monkeypatch.setenv("GROQ_API_KEY", "gsk_env")
    assert stt.transcribe(b"x", ".wav") == ("from env", "groq")
    assert sent.requests[0][0].get_header("Authorization") == "Bearer gsk_env"


def test_without_parakeet_or_a_key_it_says_so(monkeypatch, no_parakeet, no_network):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(stt.SpeechError, match="no speech to text engine answered.*parakeet"):
        stt.transcribe(b"x", ".webm")


def test_a_failing_groq_raises_with_both_reasons(monkeypatch, no_parakeet):
    def down(req, timeout=0):
        raise OSError("429 Too Many Requests")

    monkeypatch.setattr(stt.urllib.request, "urlopen", down)
    with pytest.raises(stt.SpeechError, match="parakeet.*Apple silicon.*groq.*429"):
        stt.transcribe(b"x", ".webm", groq_key="gsk_test")


def test_parakeet_failing_hands_the_audio_to_groq(monkeypatch):
    class Broken:
        def transcribe(self, path):
            raise ValueError("Audio must contain at least 160 decoded samples")

    monkeypatch.setattr(stt, "_load_parakeet", lambda: Broken())
    monkeypatch.setattr(stt, "_ffmpeg", lambda: "/usr/bin/ffmpeg")
    monkeypatch.setattr(stt.urllib.request, "urlopen", Sent({"text": "cloud words"}))
    assert stt.transcribe(b"x", ".webm", groq_key="gsk") == ("cloud words", "groq")


def test_parakeet_needs_ffmpeg_on_the_path(monkeypatch, no_network):
    monkeypatch.setattr(stt, "_load_parakeet", lambda: pytest.fail("no model without ffmpeg"))
    monkeypatch.setattr(stt, "_ffmpeg", lambda: None)
    with pytest.raises(stt.SpeechError, match="ffmpeg"):
        stt.transcribe(b"x", ".webm", groq_key="")


def test_an_odd_suffix_is_made_safe(parakeet, no_network):
    stt.transcribe(b"RIFF....", "../../evil sh", groq_key="")
    assert parakeet.paths[0].name == "speech.evils"
    stt.transcribe(b"RIFF....", "", groq_key="")
    assert parakeet.paths[1].name == "speech.webm"


def test_silence_is_an_answer_too(monkeypatch, no_network):
    model = Model(words="   ")
    monkeypatch.setattr(stt, "_load_parakeet", lambda: model)
    monkeypatch.setattr(stt, "_ffmpeg", lambda: "/usr/bin/ffmpeg")
    assert stt.transcribe(b"RIFF....", ".webm", groq_key="") == ("", "parakeet")


def test_available_lists_the_engines_that_could_answer(monkeypatch):
    monkeypatch.setattr(stt, "_parakeet_installed", lambda: True)
    monkeypatch.setattr(stt, "_ffmpeg", lambda: "/usr/bin/ffmpeg")
    assert stt.available(groq_key="gsk") == ["parakeet", "groq"]
    monkeypatch.setattr(stt, "_ffmpeg", lambda: None)
    assert stt.available(groq_key="") == []
