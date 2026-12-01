"""Raw speech audio and its WAV wrapper (game/voice/audio.py)."""

import io
import wave

from game.voice import audio


def test_to_wav_is_24_khz_16_bit_mono():
    pcm = b"\x01\x00" * 2400
    with wave.open(io.BytesIO(audio.to_wav(pcm)), "rb") as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 24000)
        assert w.readframes(w.getnframes()) == pcm


def test_silence_is_zero_frames_of_that_length():
    quiet = audio.silence(0.25)
    assert len(quiet) == 6000 * 2
    assert not any(quiet)


def test_lengths_in_ms_from_pcm_and_from_wav():
    pcm = audio.silence(1.5)
    assert audio.pcm_ms(pcm) == 1500
    assert audio.wav_ms(audio.to_wav(pcm)) == 1500
