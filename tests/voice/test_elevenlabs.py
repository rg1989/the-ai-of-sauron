"""The ElevenLabs engine (game/voice/elevenlabs.py), against a scripted HTTP stand-in: PCM16 24 kHz out, the voice of
the character, the mood as ElevenLabs' direction tags. Ported from the old dm/voices/elevenlabs.py."""

import urllib.error

import pytest

from game.voice import elevenlabs
from game.voice.engines import make_engine

NIB = {"id": "SDARFhQygpPvpLh7Ad1B", "name": "Odd Todd", "speed": 1.05}


class Fetch:
    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls = []

    def __call__(self, url, body, headers, timeout):
        self.calls.append({"url": url, "body": body, "headers": headers, "timeout": timeout})
        answer = self.answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return answer


def engine(fetch, model="eleven_v4_turbo"):
    return elevenlabs.ElevenLabsEngine(key="test-key", model=model, fetch=fetch)


def test_a_line_asks_for_pcm_at_24_khz_in_the_characters_voice():
    fetch = Fetch(b"\x01\x00" * 2400)
    pcm = engine(fetch).synth("Pies are mine.", "", NIB)
    assert pcm == b"\x01\x00" * 2400
    call = fetch.calls[0]
    assert call["url"] == "https://api.elevenlabs.io/v1/text-to-speech/SDARFhQygpPvpLh7Ad1B?output_format=pcm_24000"
    assert call["headers"]["xi-api-key"] == "test-key"
    assert call["body"]["text"] == "Pies are mine."
    assert call["body"]["model_id"] == "eleven_v4_turbo"
    assert call["body"]["voice_settings"] == {"speed": 1.05}


def test_a_voice_with_no_speed_sends_no_voice_settings():
    fetch = Fetch(b"\x00\x00")
    engine(fetch).synth("Hello.", "", {"id": "SDARFhQygpPvpLh7Ad1B"})
    assert "voice_settings" not in fetch.calls[0]["body"]


def test_the_mood_leads_the_line_as_direction_tags_that_are_never_spoken():
    fetch = Fetch(b"\x00\x00")
    engine(fetch).synth("Who goes there?", "nervous, quick", NIB)
    assert fetch.calls[0]["body"]["text"] == "[nervous] [quick] Who goes there?"


def test_a_voices_direction_leads_every_line_before_the_mood():
    """docs/notes/voices-cast.md: a voice may carry a standing direction (Fizzwick's strong accent)."""
    fetch = Fetch(b"\x00\x00")
    spec = {"id": "ztyYYqlYMny7nllhThgo", "direction": "strong German accent"}
    engine(fetch).synth("Two coppers, counted twice.", "precise", spec)
    assert fetch.calls[0]["body"]["text"] == "[strong German accent] [precise] Two coppers, counted twice."


def test_our_sound_tags_become_elevenlabs_audio_tags():
    fetch = Fetch(b"\x00\x00")
    engine(fetch).synth("Oh <laughs> fine. <short pause> Go on.", "", NIB)
    assert fetch.calls[0]["body"]["text"] == "Oh [laughs] fine. [pause] Go on."


def test_an_odd_byte_at_the_end_is_dropped_so_the_frames_stay_whole():
    assert engine(Fetch(b"\x01\x00\x02")).synth("Hi.", "", NIB) == b"\x01\x00"


def test_a_line_with_nothing_to_say_is_silence_without_a_call():
    fetch = Fetch()
    pcm = engine(fetch).synth("<short pause>", "", NIB)
    assert pcm and not any(pcm) and fetch.calls == []


def test_a_voice_without_an_elevenlabs_id_fails_and_the_line_plays_as_text():
    with pytest.raises(ValueError, match="no ElevenLabs voice"):
        engine(Fetch()).synth("Hello.", "", {"voice": "bm_george"})


def test_an_empty_answer_or_an_http_error_fails():
    with pytest.raises(RuntimeError, match="no audio"):
        engine(Fetch(b"")).synth("Hello.", "", NIB)
    bad = urllib.error.HTTPError("https://x", 401, "Unauthorized", {}, None)
    with pytest.raises(urllib.error.HTTPError):
        engine(Fetch(bad)).synth("Hello.", "", NIB)


def test_no_key_fails_before_any_call():
    fetch = Fetch()
    with pytest.raises(RuntimeError, match="ELEVENLABS_API_KEY"):
        elevenlabs.ElevenLabsEngine(key="", fetch=fetch).synth("Hello.", "", NIB)
    assert fetch.calls == []


def test_the_engine_speaks_with_the_elevenlabs_voice_and_keeps_clips_but_prepares_none():
    made = engine(Fetch())
    assert (made.name, made.voice_key, made.keeps, made.prepares) == ("elevenlabs", "elevenlabs", True, False)
    made.warm()  # nothing to load


def test_make_engine_makes_it_with_the_key_and_model(tmp_path):
    made = make_engine("elevenlabs", tmp_path, key="test-key", model="eleven_v4")
    assert isinstance(made, elevenlabs.ElevenLabsEngine)
    assert (made.key, made.model) == ("test-key", "eleven_v4")
