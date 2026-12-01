"""The decider (docs/decisions.md section 1): Cloudflare's Clef models asked over a fake send, never the network."""

import json
import urllib.error

from game.decide.decider import CAP, Decider, make_decider
from game.decide.usage import Usage

ACCOUNT = "acc-123"
TOKEN = "secret-token-xyz"
QUESTIONS = {
    "maple": {"type": "choice", "instructions": "What next?", "criteria": {"a0": "bake", "a1": "sweep"}},
}
ANSWERS = {
    "maple": {"type": "choice", "choice": "a0", "probabilities": {"a0": 0.8, "a1": 0.2}, "confidence": 0.6},
}


def reply(answers=ANSWERS, input_tokens=1000):
    return {
        "result": {"model": "clef-flash", "answers": answers, "usage": {"input_tokens": input_tokens}},
        "success": True,
    }


class Send:
    """A fake POST: records each call and returns (or raises) the next scripted reply."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []

    def __call__(self, url, token, body, timeout):
        self.calls.append({"url": url, "token": token, "body": body, "timeout": timeout})
        out = self.replies.pop(0)
        if isinstance(out, BaseException):
            raise out
        return out


class Wall:
    """A wall clock (seconds since 1970) a test moves."""

    def __init__(self, now=1_763_337_600.0):  # 2025-11-17 00:00 UTC
        self.now = now

    def __call__(self):
        return self.now


def decider(tmp_path, send, wall=None, ticks=None):
    usage = Usage(tmp_path / "usage" / "decide-usage.json", clock=wall or Wall())
    times = iter(ticks or [0.0, 0.3] * 20)
    return Decider(ACCOUNT, TOKEN, usage, send=send, clock=lambda: next(times))


def test_ask_posts_the_questions_and_returns_the_answers(tmp_path):
    send = Send(reply())
    d = decider(tmp_path, send)
    answers = d.ask("clef-flash", "Thimblewick at noon", QUESTIONS)
    assert answers == ANSWERS
    call = send.calls[0]
    assert call["url"] == f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/ai/run/@cf/cloudflare/clef-flash"
    assert call["token"] == TOKEN
    assert call["body"] == {"model": "clef-flash", "state": "Thimblewick at noon", "questions": QUESTIONS}
    assert call["timeout"] == 2.0


def test_neurons_are_counted_from_the_input_tokens_by_the_models_rate(tmp_path):
    send = Send(reply(input_tokens=1_000_000), reply(input_tokens=1_000_000))
    d = decider(tmp_path, send)
    d.ask("clef-flash", "s", QUESTIONS)
    assert round(d.usage.today()) == 3455
    d.ask("clef", "s", QUESTIONS)
    assert round(d.usage.today()) == 3455 + 21818


def test_the_usage_file_holds_the_utc_day_and_the_neurons(tmp_path):
    d = decider(tmp_path, Send(reply(input_tokens=200_000)))
    d.ask("clef-flash", "s", QUESTIONS)
    kept = json.loads((tmp_path / "usage" / "decide-usage.json").read_text())
    assert kept["day"] == "2025-11-17"
    assert round(kept["neurons"], 1) == 691.0


def test_over_the_cap_every_ask_is_none_without_a_call(tmp_path):
    send = Send(reply(input_tokens=3_000_000), reply())
    d = decider(tmp_path, send)
    assert d.ask("clef-flash", "s", QUESTIONS) is not None  # 10,365 neurons: over the cap now
    assert d.usage.today() >= CAP
    assert d.ask("clef-flash", "s", QUESTIONS) is None
    assert len(send.calls) == 1


def test_the_cap_resets_on_the_next_utc_day(tmp_path):
    wall = Wall()
    send = Send(reply(input_tokens=3_000_000), reply())
    d = decider(tmp_path, send, wall)
    d.ask("clef-flash", "s", QUESTIONS)
    wall.now += 24 * 3600
    assert d.usage.today() == 0
    assert d.ask("clef-flash", "s", QUESTIONS) == ANSWERS


def test_the_cap_counts_what_another_run_spent_today(tmp_path):
    path = tmp_path / "usage" / "decide-usage.json"
    path.parent.mkdir()
    path.write_text(json.dumps({"day": "2025-11-17", "neurons": 9000}))
    send = Send(reply())
    assert decider(tmp_path, send).ask("clef-flash", "s", QUESTIONS) is None
    assert send.calls == []


def test_a_failed_call_is_none_and_never_raises(tmp_path, caplog):
    failures = [
        urllib.error.HTTPError("u", 401, "Unauthorized", {}, None),
        urllib.error.URLError("no route"),
        TimeoutError("timed out"),
        ValueError("not json"),
    ]
    d = decider(tmp_path, Send(*failures))
    for _ in failures:
        assert d.ask("clef-flash", "s", QUESTIONS) is None
    assert TOKEN not in caplog.text
    assert ACCOUNT not in caplog.text


def test_a_reply_without_answers_is_none(tmp_path):
    d = decider(tmp_path, Send({"success": False, "errors": [{"message": "bad"}]}))
    assert d.ask("clef-flash", "s", QUESTIONS) is None


def test_a_slow_valid_reply_is_kept_and_its_neurons_count(tmp_path):
    d = decider(tmp_path, Send(reply(input_tokens=1_000_000)), ticks=[0.0, 2.5])
    assert d.ask("clef-flash", "s", QUESTIONS) == ANSWERS
    assert round(d.usage.today()) == 3455


def test_one_log_line_per_call_names_model_questions_ms_and_neurons(tmp_path, caplog):
    caplog.set_level("INFO", logger="game.decide")
    d = decider(tmp_path, Send(reply(input_tokens=1000)))
    d.ask("clef-flash", "s", QUESTIONS)
    lines = [r.getMessage() for r in caplog.records if r.name == "game.decide"]
    assert len(lines) == 1
    assert "clef-flash" in lines[0] and "1 questions" in lines[0] and "300 ms" in lines[0]
    assert "neurons today" in lines[0]


def test_no_decider_without_both_keys_or_when_off(tmp_path):
    usage = tmp_path / "u.json"
    assert make_decider("", TOKEN, "on", usage) is None
    assert make_decider(ACCOUNT, "", "on", usage) is None
    assert make_decider(ACCOUNT, TOKEN, "off", usage) is None
    made = make_decider(ACCOUNT, TOKEN, "on", usage)
    assert isinstance(made, Decider)
    assert TOKEN not in repr(made)
    assert not usage.exists()  # nothing is written before the first call


def test_a_timed_out_call_still_counts_its_estimated_neurons(tmp_path):
    # review: Cloudflare most likely finishes and bills a request the game gave up on after LIMIT seconds
    ask = decider(tmp_path, Send(TimeoutError("timed out")))
    assert ask.ask("clef", {"x": "y" * 4000}, QUESTIONS) is None
    assert ask.usage.today() > 0


def test_a_refused_connection_counts_nothing(tmp_path):
    ask = decider(tmp_path, Send(urllib.error.URLError(ConnectionRefusedError())))
    assert ask.ask("clef", "state", QUESTIONS) is None
    assert ask.usage.today() == 0


def test_a_broken_count_file_fails_closed_and_never_raises(tmp_path):
    # review: {"neurons": null} made every ask raise, and every player message trip
    path = tmp_path / "usage" / "decide-usage.json"
    path.parent.mkdir(parents=True)
    for broken in (
        '{"day": "2025-11-17", "neurons": null}',
        '{"day": "2025-11-17", "neurons": -5}',
        '{"day": "2025-11-17", "neurons": "x"}',
    ):
        path.write_text(broken)
        usage = Usage(path, clock=Wall(), broken_as=CAP)
        assert usage.today() == CAP
        send = Send(reply())
        assert Decider(ACCOUNT, TOKEN, usage, send=send, clock=lambda: 0.0).ask("clef", "s", QUESTIONS) is None
        assert send.calls == []
