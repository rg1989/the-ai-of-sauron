"""Raw speech audio. Every engine returns PCM16: 16-bit, 24 kHz, mono frames. to_wav wraps them for the browser.
Ported from the old dm/voices/audio.py. Depends on nothing else in game."""

import io
import wave

RATE = 24000  # frames per second
WIDTH = 2  # bytes per frame


def to_wav(pcm: bytes) -> bytes:
    """The PCM16 frames as a WAV file."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(WIDTH)
        w.setframerate(RATE)
        w.writeframes(pcm)
    return buf.getvalue()


def silence(seconds: float) -> bytes:
    """That many seconds of PCM16 silence."""
    return b"\0" * WIDTH * int(seconds * RATE)


def pcm_ms(pcm: bytes) -> int:
    """How long PCM16 frames play, in milliseconds."""
    return round(len(pcm) / WIDTH / RATE * 1000)


def wav_ms(wav: bytes) -> int:
    """How long a WAV file plays, in milliseconds."""
    with wave.open(io.BytesIO(wav), "rb") as w:
        return round(w.getnframes() / w.getframerate() * 1000)
