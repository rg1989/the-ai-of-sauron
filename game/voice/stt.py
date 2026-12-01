"""Speech to text, the first engine that answers: Parakeet runs locally (Apple silicon only; it decodes the audio
with ffmpeg, which must be on PATH); Groq's Whisper (whisper-large-v3-turbo, free tier) runs when GROQ_API_KEY is
set (the hub, any machine without Parakeet). No paid engine. Ported from the old dm/voices/stt.py without Gemini.
Depends on nothing else in game."""

import importlib.util
import json
import logging
import os
import re
import shutil
import tempfile
import threading
import urllib.request
import uuid
from collections.abc import Callable
from pathlib import Path

log = logging.getLogger("game.voice.stt")

PARAKEET_MODEL = "mlx-community/parakeet-tdt-0.6b-v2"  # 2.4 GB, in ~/.cache/huggingface after the first load
GROQ_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
GROQ_MODEL = "whisper-large-v3-turbo"
USER_AGENT = "ai-dm"  # Cloudflare refuses Python's own User-Agent (error 1010)
TIMEOUT = 30
MIME = {".webm": "audio/webm", ".wav": "audio/wav", ".mp4": "audio/mp4", ".ogg": "audio/ogg", ".m4a": "audio/mp4"}

_parakeet: dict = {}  # "model" -> the loaded Parakeet model, once
_load_lock = threading.Lock()
_run_lock = threading.Lock()  # one transcription at a time on the local model


class SpeechError(RuntimeError):
    """No speech to text engine answered."""


def transcribe(audio: bytes, suffix: str = ".webm", hint: str = "", *, groq_key: str | None = None) -> tuple[str, str]:
    """The words in the audio and the engine that heard them: (text, "parakeet" | "groq"). hint: comma-separated
    names (heroes, people, places) that help Whisper spell them. groq_key None reads GROQ_API_KEY."""
    suffix = _safe_suffix(suffix)
    reasons = []
    for name, engine in _engines(_groq_key(groq_key)):
        try:
            return engine(audio, suffix, hint), name
        except Exception as err:  # noqa: BLE001 - the next engine may still answer
            log.warning("%s speech to text failed: %s", name, err)
            reasons.append(f"{name}: {err}")
    raise SpeechError("no speech to text engine answered: " + "; ".join(reasons))


def available(groq_key: str | None = None) -> list[str]:
    """The engines that could answer on this machine, in order (for the server's start log)."""
    found = []
    if _parakeet_installed() and _ffmpeg():
        found.append("parakeet")
    if _groq_key(groq_key):
        found.append("groq")
    return found


def warm() -> bool:
    """Load the Parakeet model now (about 40 s the first time), so the first talk is fast. Run it in a thread."""
    try:
        _load_parakeet()
    except Exception as err:  # noqa: BLE001 - not on this machine: Groq answers instead
        log.info("parakeet unavailable: %s", err)
        return False
    return True


def _engines(groq_key: str) -> list[tuple[str, Callable]]:
    engines: list[tuple[str, Callable]] = [
        ("parakeet", lambda audio, suffix, hint: _parakeet_text(audio, suffix, hint, has_fallback=bool(groq_key)))
    ]
    if groq_key:
        engines.append(("groq", lambda audio, suffix, hint: _groq_text(audio, suffix, hint, groq_key)))
    return engines


def _groq_key(groq_key: str | None) -> str:
    return os.environ.get("GROQ_API_KEY", "") if groq_key is None else groq_key


def _safe_suffix(suffix: str) -> str:
    letters = re.sub(r"[^a-z0-9]", "", (suffix or "").lower())[:5]
    return "." + (letters or "webm")


def _ffmpeg() -> str | None:
    return shutil.which("ffmpeg")


def _parakeet_installed() -> bool:
    return importlib.util.find_spec("parakeet_mlx") is not None


def _load_parakeet():
    with _load_lock:
        if "model" not in _parakeet:
            from parakeet_mlx import from_pretrained

            _parakeet["model"] = from_pretrained(PARAKEET_MODEL)
        return _parakeet["model"]


def _parakeet_text(audio: bytes, suffix: str, hint: str, *, has_fallback: bool = False) -> str:
    """Parakeet does not take a hint. Fails over immediately to Groq if Parakeet is mid-warmup."""
    if not _ffmpeg():
        raise RuntimeError("ffmpeg is not on PATH (Parakeet decodes the audio with it)")
    if has_fallback and "model" not in _parakeet and _load_lock.locked():
        raise RuntimeError("parakeet is still loading")
    model = _load_parakeet()
    with tempfile.TemporaryDirectory(prefix="stt-") as folder:
        path = Path(folder) / f"speech{suffix}"
        path.write_bytes(audio)
        with _run_lock:
            return model.transcribe(path).text.strip()


def _groq_text(audio: bytes, suffix: str, hint: str, key: str) -> str:
    """Groq's Whisper. The hint's names go in the prompt, so Whisper spells them as the game does."""
    fields = {"model": GROQ_MODEL, "response_format": "json", "language": "en", "temperature": "0"}
    if hint:
        fields["prompt"] = f"Names: {hint}."[:800]
    body, kind = _form(fields, audio, f"speech{suffix}", MIME.get(suffix, "audio/webm"))
    head = {"Authorization": f"Bearer {key}", "Content-Type": kind, "User-Agent": USER_AGENT}
    req = urllib.request.Request(GROQ_URL, body, head)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as reply:
        return str(json.load(reply).get("text") or "").strip()


def _form(fields: dict, audio: bytes, filename: str, mime: str) -> tuple[bytes, str]:
    """A multipart form with the text fields and the audio file: (body, content type)."""
    edge = uuid.uuid4().hex
    parts = [
        f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items()
    ]
    head = (
        f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: {mime}\r\n\r\n"
    )
    tail = f"\r\n--{edge}--\r\n".encode()
    body = b"".join(parts) + head.encode() + audio + tail
    return body, f"multipart/form-data; boundary={edge}"
