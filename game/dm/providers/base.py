"""What every DM brain provider shares: the HTTP post, the retry, the errors and the reading of one JSON object.

A provider is an Asker: it says where to post (url), what (body), with which headers, and how to read the answer
(read, tokens). Asker.reply(system, user) -> the reply object ({"steps": [...], "uses_action": bool}); its shape is
checked by game/dm/reply.py, never here. One request per call, not streamed: the whole reply is checked before
anything is voiced.

A total deadline covers every attempt; the first attempt is cut at first_try seconds (GLM only: a paid provider
waits the whole deadline, since a request it dropped is still billed); one retry on a transient error
(HTTP 429/5xx/529, a timeout, a lost connection, a cut-off read) or an unparsable reply (also a body that is not JSON);
BrainError otherwise. A provider that declines to answer (a refusal) is a BrainError at once: asking the same again
would be declined again. Each call logs its seconds and the token counts the provider gives, and tells them to
`tally(name, model, input, output, cached)` when the provider was made with one (game/usage/gemini_spend.py counts
Gemini's), an answer that does not parse too: it was billed all the same.
"""

import http.client
import json
import logging
import time
import urllib.error
import urllib.request
from collections.abc import Callable

from game import net_pool
from game.dm.json_mend import loads_mended

log = logging.getLogger("game.dm.brain")

DEADLINE = 45.0
FIRST_TRY = 18.0  # seconds: GLM's first attempt is cut here and tried again (play-3: one call took 43 s, most 4-9 s)
MAX_TOKENS = 4000
TRANSIENT_CODES = (429, 500, 502, 503, 504, 529)  # 529: the provider is overloaded
JSON_TAIL = "\n\nAnswer with the reply object only: one JSON object, no other text, no code fences."

Post = Callable[[str, dict, dict, float], dict]
Tally = Callable[[str, str, int, int, int], None]


class BrainError(Exception):
    pass


class Unparsable(Exception):
    pass


class Declined(BrainError):
    """The provider declined to answer (a safety refusal): not asked again."""


def http_post(url: str, body: dict, headers: dict, timeout: float) -> dict:
    """POST JSON, read the JSON answer. timeout bounds the connect and each read (the deadline is the caller's)."""
    data = json.dumps(body).encode()
    raw = net_pool.post_bytes(url, data, {"Content-Type": "application/json", **headers}, timeout)
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise Unparsable(f"the provider's answer is not JSON ({error})") from error


def is_transient(error: Exception) -> bool:
    if isinstance(error, urllib.error.HTTPError):
        return error.code in TRANSIENT_CODES
    if isinstance(error, http.client.InvalidURL):
        return False  # a bad address fails the same way every time
    return isinstance(error, ConnectionError | TimeoutError | urllib.error.URLError | http.client.HTTPException)


def json_object_in(text: str) -> dict:
    """The one JSON object in a reply's text (code fences and stray words around it are ignored; a quote left
    unescaped inside a string is mended: game/dm/json_mend.py)."""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise Unparsable("no JSON object in reply")
    try:
        found = loads_mended(text[start : end + 1])
    except json.JSONDecodeError as error:
        near = error.doc[max(0, error.pos - 40) : error.pos + 20].replace("\n", " ")
        raise Unparsable(f"no JSON object in reply ({error.msg}, near {near!r})") from error
    if not isinstance(found, dict):
        raise Unparsable("no JSON object in reply")
    return found


class Asker:
    """The retrying ask. Subclasses set `name`, `env_key` and give url(), body(), headers(), read() and tokens()."""

    name = "provider"
    env_key = ""  # the environment variable whose key this provider uses; named when there is no key
    first_try = DEADLINE  # no early cut: a paid provider still bills a request the client dropped (GlmAsker cuts)

    def __init__(
        self,
        key: str = "",
        model: str = "",
        address: str = "",
        deadline: float = DEADLINE,
        post: Post = http_post,
        pause: float = 1.0,
        clock: Callable[[], float] = time.monotonic,
        tally: Tally | None = None,
    ):
        self.key = key
        self.model = model
        self.address = address
        self.deadline = deadline
        self.post = post
        self.pause = pause
        self.clock = clock
        self.tally = tally
        self.last: dict = {}

    def missing(self) -> str | None:
        """Why this provider cannot ask now (no key), or None."""
        return None if self.key else f"no {self.env_key or 'API key'}"

    def reply(self, system: str, user: str, room: int = 0) -> dict:
        """`room`: the least reply length in tokens (game/dm/reply_room.py); 0 keeps the provider's own."""
        missing = self.missing()
        if missing:
            raise BrainError(missing)
        start = self.clock()
        for attempt in (1, 2):
            left = self.deadline - (self.clock() - start)
            if left <= 0:
                raise BrainError(f"the brain missed its {self.deadline:.0f} s deadline")
            try:
                early = attempt == 1 and not room  # a longer reply (a whole scene) is never cut early
                return self._ask(system, user, min(left, self.first_try) if early else left, start, room)
            except BrainError:
                raise
            except (Unparsable, json.JSONDecodeError) as error:
                failure = error
            except Exception as error:  # noqa: BLE001 - every transport failure is sorted below
                if not is_transient(error):
                    raise BrainError(f"brain call failed: {error}") from error
                failure = error
            log.warning("brain attempt %d failed: %s", attempt, failure)
            if attempt == 1:
                time.sleep(self.pause)
        raise BrainError(f"brain call failed: {failure}")

    def _ask(self, system: str, user: str, timeout: float, start: float, room: int = 0) -> dict:
        body = self.longer(self.body(system, user), room) if room else self.body(system, user)
        answer = self.post(self.url(), body, self.headers(), timeout)
        if not isinstance(answer, dict):
            raise Unparsable("the provider's answer is not a JSON object")
        given, made, cached = self.tokens(answer)
        self.last = {
            "seconds": round(self.clock() - start, 2),
            "input_tokens": given,
            "output_tokens": made,
            "cached_tokens": cached,
        }
        room_note = f" room={room}" if room else ""  # a longer reply asked for (game/dm/reply_room.py)
        log.info(
            "brain %s %s %.2fs in=%d out=%d%s", self.name, self.model, self.last["seconds"], given, made, room_note
        )
        self._count(given, made, cached)
        return self.read(answer)

    def url(self) -> str:
        raise NotImplementedError

    def longer(self, body: dict, room: int) -> dict:
        """The body with a reply length of at least `room` tokens (the providers' key; Gemini's is its own)."""
        for key in ("max_tokens", "max_completion_tokens"):
            if isinstance(body.get(key), int):
                body[key] = max(body[key], room)
        return body

    def body(self, system: str, user: str) -> dict:
        raise NotImplementedError

    def headers(self) -> dict:
        raise NotImplementedError

    def _count(self, given: int, made: int, cached: int) -> None:
        """Tell the tally what this answer cost; a tally that fails never throws away an answer already billed."""
        if self.tally is None:
            return
        try:
            self.tally(self.name, self.model, given, made, cached)
        except Exception:  # noqa: BLE001 - the spend count is a nicety, the answer is the game
            log.exception("brain %s: the spend tally failed", self.name)

    def read(self, answer: dict) -> dict:
        """The reply object in the provider's answer (raises Unparsable, or Declined)."""
        raise NotImplementedError

    def tokens(self, answer: dict) -> tuple[int, int, int]:
        """(input, output, cached) tokens of the answer; zeros when the provider gives none."""
        return 0, 0, 0


def count(value) -> int:
    """A token count from an answer: anything that is not a number counts 0."""
    return value if isinstance(value, int) and not isinstance(value, bool) else 0
