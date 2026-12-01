"""The decider (docs/decisions.md section 1): one POST to Cloudflare Workers AI's Clef models.

    Decider(account, token, usage, send=post, clock=time.monotonic)
    .ask(model, state, questions) -> {question id: answer} | None
    make_decider(account, token, decide, usage_path) -> Decider | None     None with no keys or DECIDE=off

`ask` is None when the decider is over its daily cap, or the call failed or took longer than LIMIT seconds: one
try, one log line, never raised. Every caller has a coded fallback for None. The neurons a call costs are its
input tokens times the model's rate (output tokens are free); at CAP neurons a UTC day every ask is None until
the next day, so nothing is billed beyond Cloudflare's free allowance (10,000 a day). The token never reaches a
log line, a repr or a file.
"""

import json
import logging
import time

from game.decide.send import post
from game.decide.usage import Usage

log = logging.getLogger("game.decide")

URL = "https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/@cf/cloudflare/{model}"
RATES = {"clef-flash": 3455, "clef": 21818}  # neurons per million input tokens
CAP = 9000  # neurons a UTC day (the free allowance is 10,000)
LIMIT = 2.0  # seconds: a slower answer is too late for the game


class Decider:
    def __init__(self, account: str, token: str, usage: Usage, send=post, clock=time.monotonic):
        self._account = account
        self._token = token
        self.usage = usage
        self._send = send
        self._clock = clock
        self._capped_on = ""  # the day the cap was last logged

    def __repr__(self) -> str:
        return f"Decider(usage={str(self.usage.path)!r})"

    def ask(self, model: str, state, questions: dict) -> dict | None:
        if model not in RATES:
            raise ValueError(f"no Clef model {model!r}")
        try:
            if self._over_cap():
                return None
        except Exception:  # noqa: BLE001 - a count that cannot be read stops the asks, never the game
            log.exception("decide: the day's count could not be read")
            return None
        started = self._clock()
        body = _body(model, state, questions)
        try:
            reply = self._send(self._url(model), self._token, body, LIMIT)
        except Exception as err:  # noqa: BLE001 - any failure is the same to the game: None
            spent = self.usage.add(_guess(body) * RATES[model] / 1_000_000) if _billed(err) else self.usage.today()
            log.warning(
                "decide %s: %d questions, failed after %.0f ms: %s, %.1f neurons today",
                model,
                len(questions),
                _ms(self, started),
                _why(err),
                spent,
            )
            return None
        ms = _ms(self, started)
        result = reply.get("result") if isinstance(reply, dict) else None
        tokens = _input_tokens(result)
        today = self.usage.add(tokens * RATES[model] / 1_000_000)
        log.info(
            "decide %s: %d questions, %d tokens in, %.0f ms, %.1f neurons today",
            model,
            len(questions),
            tokens,
            ms,
            today,
        )
        answers = result.get("answers") if isinstance(result, dict) else None
        if not isinstance(answers, dict):
            return None
        if ms > LIMIT * 1000:
            log.warning("decide %s: slow reply (%.0f ms > %.0f ms), keeping valid answers", model, ms, LIMIT * 1000)
        return answers

    def _url(self, model: str) -> str:
        return URL.format(account=self._account, model=model)

    def _over_cap(self) -> bool:
        if self.usage.today() < CAP:
            return False
        day = self.usage.day()
        if self._capped_on != day:
            self._capped_on = day
            log.warning("decide: %d neurons spent today (UTC): no more asks until tomorrow", CAP)
        return True


def _guess(body: dict) -> int:
    """The input tokens of a request with no answer: about four characters a token."""
    return len(json.dumps(body, ensure_ascii=False)) // 4


def _billed(err: BaseException) -> bool:
    """A request that reached Cloudflare and was then given up on (a timeout, a reset) is billed all the same; a
    connection refused before sending, or an HTTP refusal, is not."""
    reason = getattr(err, "reason", err)
    if isinstance(reason, ConnectionRefusedError):
        return False
    return isinstance(reason, TimeoutError | ConnectionResetError) or isinstance(
        err, TimeoutError | ConnectionResetError
    )


def _body(model: str, state, questions: dict) -> dict:
    return {"model": model, "state": state, "questions": questions}


def _ms(decider: Decider, started: float) -> float:
    return (decider._clock() - started) * 1000


def _input_tokens(result) -> int:
    usage = result.get("usage") if isinstance(result, dict) else None
    try:
        return int((usage or {}).get("input_tokens", 0))
    except (TypeError, ValueError):
        return 0


def _why(err: Exception) -> str:
    """What went wrong, without the URL (it names the account) or anything the server echoed."""
    code = getattr(err, "code", None)
    return f"{type(err).__name__} {code}" if code else type(err).__name__


def make_decider(account: str, token: str, decide: str, usage_path) -> Decider | None:
    if decide == "off" or not account or not token:
        return None
    return Decider(account, token, Usage(usage_path, broken_as=CAP))
