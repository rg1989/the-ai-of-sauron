"""ElevenLabs: the best acting, paid per character. Ported from the old dm/voices/elevenlabs.py el_text() and el_tts():
POST https://api.elevenlabs.io/v1/text-to-speech/<voice id>?output_format=pcm_24000 with the xi-api-key header gives
raw PCM16 24 kHz mono, the frames every engine returns. Which voice a character has is content: the "elevenlabs"
entry beside its Kokoro voice in content/catalog/voices.json ({"id", "name", "speed"?}), checked at load by
game/content/check_voices_eleven.py, never cast at runtime (most ids are the old game's castings of these people).

How a mood shapes the voice, as the old game did it: the first three words of the line's style lead the text as
ElevenLabs direction tags ("nervous, quick" -> "[nervous] [quick] ..."), performed and never spoken; our sound tags
become its audio tags (<laughs> -> [laughs], <short pause> -> [pause]); the voice's own speed goes in voice_settings.
A line ElevenLabs cannot make fails (the speaker plays it as text): there is no fallback to another engine.

balance(key, get=http_json) -> {"used", "limit", "resets", "plan"}: the plan's characters this period, a free read
of GET /v1/user/subscription (character_count, character_limit, next_character_count_reset_unix, tier: read on
2026-11-18 from elevenlabs.io/docs/api-reference/user/subscription/get). It needs the key's "User" permission.
"""

import http.client
import json
import logging
import re
import time
import urllib.error
import urllib.parse
from collections.abc import Callable
from datetime import UTC, datetime

from game import net_pool
from game.voice.audio import WIDTH, silence
from game.voice.tags import ANY_TAG

log = logging.getLogger("game.voice.elevenlabs")
TRANSIENT_CODES = (429, 500, 502, 503, 504)

API = "https://api.elevenlabs.io"
MODEL = "eleven_v4_turbo"  # the old game's model for characters: 0.5 credit a character
TIMEOUT = 30.0  # seconds; the old game waited its TTS_TIMEOUT 15 s + 15
BALANCE_TIMEOUT = 6.0  # seconds the Usage tab waits for the subscription read
NOTHING_SECONDS = 0.25  # what a line with no words becomes
TAGS = {
    "whispers": "[whispers]",
    "whispering": "[whispers]",
    "laugh": "[laughs]",
    "laughs": "[laughs]",
    "sigh": "[sighs]",
    "sighs": "[sighs]",
    "gasp": "[gasps]",
    "short pause": "[pause]",
    "long pause": "[long pause]",
}
_SPACES = re.compile(r"\s{2,}")
_WORDS = re.compile(r"[A-Za-z]")

Fetch = Callable[[str, dict, dict, float], bytes]
Get = Callable[[str, dict, float], object]


def http_bytes(url: str, body: dict, headers: dict, timeout: float) -> bytes:
    """POST JSON, read the raw answer (the PCM frames) over a pooled keep-alive connection."""
    data = json.dumps(body).encode()
    return net_pool.post_bytes(url, data, {"Content-Type": "application/json", **headers}, timeout)


def http_json(url: str, headers: dict, timeout: float):
    """GET, read the JSON answer over a pooled keep-alive connection."""
    return json.loads(net_pool.get_bytes(url, headers, timeout).decode("utf-8"))


def _is_transient(err: Exception) -> bool:
    if isinstance(err, urllib.error.HTTPError):
        return err.code in TRANSIENT_CODES
    return isinstance(err, ConnectionError | TimeoutError | urllib.error.URLError | http.client.HTTPException)


def balance(key: str, get: Get = http_json, timeout: float = BALANCE_TIMEOUT) -> dict:
    """The plan's characters used and its limit this period, when it resets (ISO, UTC) and the plan's name. Raises
    RuntimeError with no key (nothing is sent), ValueError for an answer without the numbers, and whatever the
    transport raises (urllib's HTTPError 401/403 for a key that may not read the account)."""
    if not key:
        raise RuntimeError("no ElevenLabs key")
    answer = get(f"{API}/v1/user/subscription", {"xi-api-key": key}, timeout)
    if not isinstance(answer, dict):
        raise ValueError("the subscription answer is not an object")
    used, limit = answer.get("character_count"), answer.get("character_limit")
    if not (_whole(used) and _whole(limit)):
        raise ValueError("the subscription answer has no character counts")
    return {
        "used": used,
        "limit": limit,
        "resets": _iso(answer.get("next_character_count_reset_unix")),
        "plan": str(answer.get("tier") or ""),
    }


def _whole(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _iso(unix) -> str | None:
    if not isinstance(unix, int | float) or isinstance(unix, bool):
        return None
    return datetime.fromtimestamp(unix, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def el_text(text: str, mood: str, direction: str = "") -> str:
    """Our sound tags as ElevenLabs audio tags; the voice's standing direction (docs/notes/voices-cast.md: Fizzwick's
    strong accent) and then the mood lead the line as direction tags."""
    body = ANY_TAG.sub(lambda m: TAGS.get(m.group(1).strip().lower(), ""), text or "")
    words = [str(direction or "").strip()] + [w.strip() for w in str(mood or "").split(",")[:3]]
    lead = " ".join(f"[{w}]" for w in words if w and len(w) < 30)
    return _SPACES.sub(" ", f"{lead} {body}").strip()


class ElevenLabsEngine:
    name = "elevenlabs"
    voice_key = "elevenlabs"  # the voices.json entry this engine speaks with
    keeps = True  # a clip made once is kept: it was paid for
    prepares = False  # the fixed lines are made when a game speaks them, not ahead (they cost money)

    def __init__(
        self,
        key: str,
        model: str = MODEL,
        fetch: Fetch = http_bytes,
        timeout: float = TIMEOUT,
        pause: float = 0.5,
    ):
        self.key = key
        self.model = model or MODEL
        self.fetch = fetch
        self.timeout = timeout
        self.pause = pause

    @property
    def kept_as(self) -> str:
        """The name its clips are kept under (game/voice/kept.py): the default model keeps the bare name, so the
        clips paid for before a model could be chosen still play; another model keeps its own."""
        return self.name if self.model == MODEL else f"{self.name}:{self.model}"

    def warm(self) -> None:
        return None

    def synth(self, text: str, mood: str, spec: dict) -> bytes:
        voice = (spec or {}).get("id")
        if not voice:
            raise ValueError("no ElevenLabs voice for this line (content/catalog/voices.json)")
        if not self.key:
            raise RuntimeError("no ELEVENLABS_API_KEY (or a key typed in the settings)")
        if not _WORDS.search(ANY_TAG.sub("", text or "")):
            return silence(NOTHING_SECONDS)
        url, body, headers = self._url(voice), self._body(text, mood, spec), {"xi-api-key": self.key}
        pcm = b""
        for attempt in (1, 2):
            try:
                pcm = self.fetch(url, body, headers, self.timeout)
                break
            except Exception as err:
                if attempt == 2 or not _is_transient(err):
                    raise
                log.warning("ElevenLabs transient error (%s), retrying once", err)
                if self.pause > 0:
                    time.sleep(self.pause)
        if not pcm:
            raise RuntimeError("ElevenLabs sent no audio")
        return pcm[: len(pcm) - len(pcm) % WIDTH]

    def _url(self, voice: str) -> str:
        return f"{API}/v1/text-to-speech/{urllib.parse.quote(voice, safe='')}?output_format=pcm_24000"

    def _body(self, text: str, mood: str, spec: dict) -> dict:
        body = {"text": el_text(text, mood, (spec or {}).get("direction", "")), "model_id": self.model}
        if spec.get("speed"):
            body["voice_settings"] = {"speed": spec["speed"]}
        return body
