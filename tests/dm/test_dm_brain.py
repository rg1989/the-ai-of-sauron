"""The GLM brain over Z.AI's Anthropic-compatible endpoint, with a fake transport (no network)."""

import http.client
import json
import urllib.error

import pytest

from game.dm.brain import DEFAULT_MODEL, FIRST_TRY, Brain, BrainError, Unparsable, http_post
from game.dm.fake import FakeBrain

GOOD = {"steps": [{"say": {"by": "narrator", "text": "Hello.", "mood": "warm"}}], "uses_action": False}
USAGE = {"input_tokens": 1200, "output_tokens": 80}


def text_answer(obj, wrap=False):
    text = json.dumps(obj)
    if wrap:
        text = f"```json\n{text}\n```"
    return {"content": [{"type": "text", "text": text}], "usage": USAGE}


class Post:
    """A scripted transport: each call pops the next answer (a dict), raises it (an exception) or calls it."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls = []

    def __call__(self, url, body, headers, timeout):
        self.calls.append({"url": url, "body": body, "headers": headers, "timeout": timeout})
        answer = self.answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        if callable(answer):
            return answer(url, body, headers, timeout)
        return answer


def http_error(code):
    return urllib.error.HTTPError("https://x", code, "boom", {}, None)


def brain(post, **more):
    return Brain(key="k-test", model="glm-test", post=post, pause=0, **more)


def test_no_key_is_a_brain_error():
    with pytest.raises(BrainError, match="no ZAI_API_KEY"):
        Brain(key="", post=Post()).reply("s", "u")


def test_the_request_is_anthropic_shaped_with_thinking_off():
    post = Post(text_answer(GOOD))
    brain(post).reply("SYSTEM", "USER")
    call = post.calls[0]
    assert call["url"].endswith("/v1/messages")
    assert call["headers"]["Authorization"] == "Bearer k-test"
    assert call["headers"]["anthropic-version"] == "2023-06-01"
    body = call["body"]
    assert body["model"] == "glm-test"
    assert body["thinking"] == {"type": "disabled"}
    assert body["system"] == "SYSTEM"
    assert body["messages"][0]["role"] == "user"
    assert body["messages"][0]["content"].startswith("USER")
    assert "tools" not in body
    assert body["max_tokens"] >= 1000


def test_plain_json_mode_reads_one_object_even_in_fences():
    assert brain(Post(text_answer(GOOD, wrap=True))).reply("s", "u") == GOOD


def test_the_model_comes_from_dm_model(monkeypatch):
    monkeypatch.setenv("DM_MODEL", "glm-other")
    post = Post(text_answer(GOOD))
    Brain(key="k", post=post, pause=0).reply("s", "u")
    assert post.calls[0]["body"]["model"] == "glm-other"


def test_the_default_model(monkeypatch):
    monkeypatch.delenv("DM_MODEL", raising=False)
    assert Brain(key="k").model == DEFAULT_MODEL == "glm-5.3"


def test_a_transient_error_is_retried_once():
    post = Post(http_error(429), text_answer(GOOD))
    assert brain(post).reply("s", "u") == GOOD
    assert len(post.calls) == 2


def test_a_timeout_or_connection_error_is_retried_once():
    assert brain(Post(TimeoutError(), text_answer(GOOD))).reply("s", "u") == GOOD
    assert brain(Post(urllib.error.URLError("down"), text_answer(GOOD))).reply("s", "u") == GOOD


def test_two_transient_errors_give_up():
    with pytest.raises(BrainError, match="503"):
        brain(Post(http_error(503), http_error(503))).reply("s", "u")


def test_an_overloaded_provider_is_retried():
    post = Post(http_error(529), text_answer(GOOD))
    assert brain(post).reply("s", "u") == GOOD
    assert len(post.calls) == 2


def test_a_body_that_is_not_json_is_retried():
    post = Post(json.JSONDecodeError("x", "", 0), text_answer(GOOD))
    assert brain(post).reply("s", "u") == GOOD
    assert len(post.calls) == 2


def test_a_cut_off_read_is_retried():
    post = Post(http.client.IncompleteRead(b"{"), text_answer(GOOD))
    assert brain(post).reply("s", "u") == GOOD
    assert len(post.calls) == 2


def test_http_post_turns_a_non_json_body_into_unparsable(monkeypatch):
    monkeypatch.setattr(
        "game.dm.providers.base.net_pool.post_bytes",
        lambda url, body, headers, timeout: b"<html>Bad gateway</html>",
    )
    with pytest.raises(Unparsable):
        http_post("https://x", {}, {}, 1.0)


def test_a_client_error_is_not_retried():
    post = Post(http_error(400), text_answer(GOOD))
    with pytest.raises(BrainError, match="400"):
        brain(post).reply("s", "u")
    assert len(post.calls) == 1


def test_an_unparsable_reply_is_retried_once():
    bad = {"content": [{"type": "text", "text": "Once upon a time"}], "usage": USAGE}
    assert brain(Post(bad, text_answer(GOOD))).reply("s", "u") == GOOD
    with pytest.raises(BrainError, match="no JSON object"):
        brain(Post(bad, bad)).reply("s", "u")


def test_thinking_blocks_are_ignored():
    answer = text_answer(GOOD)
    answer["content"].insert(0, {"type": "thinking", "thinking": "Keep it simple {not json"})
    assert brain(Post(answer)).reply("s", "u") == GOOD


def test_the_deadline_is_passed_to_the_transport():
    post = Post(text_answer(GOOD))
    brain(post, deadline=30.0).reply("s", "u")
    assert 0 < post.calls[0]["timeout"] <= 30.0


class Clock:
    """A fake monotonic clock that a slow transport moves forward."""

    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now


def test_time_spent_on_the_first_attempt_shortens_the_second():
    clock = Clock()

    def slow_failure(url, body, headers, timeout):
        clock.now += 20.0
        raise TimeoutError()

    post = Post(slow_failure, text_answer(GOOD))
    assert brain(post, deadline=45.0, clock=clock).reply("s", "u") == GOOD
    assert post.calls[0]["timeout"] == pytest.approx(FIRST_TRY)
    assert post.calls[1]["timeout"] == pytest.approx(25.0)


def test_a_slow_first_attempt_is_cut_short_and_tried_again():
    # play-3 break: one call took 43.3 s, so one answer waited 54.8 s; most calls take 4-9 s
    post = Post(TimeoutError(), text_answer(GOOD))
    assert brain(post, deadline=45.0).reply("s", "u") == GOOD
    assert post.calls[0]["timeout"] == pytest.approx(FIRST_TRY) and FIRST_TRY <= 20.0
    assert post.calls[1]["timeout"] > FIRST_TRY


def test_a_first_attempt_that_uses_the_whole_deadline_leaves_no_second():
    clock = Clock()

    def slow_failure(url, body, headers, timeout):
        clock.now += 50.0
        raise TimeoutError()

    post = Post(slow_failure, text_answer(GOOD))
    with pytest.raises(BrainError, match="deadline"):
        brain(post, deadline=45.0, clock=clock).reply("s", "u")
    assert len(post.calls) == 1


def test_no_time_left_is_a_brain_error():
    with pytest.raises(BrainError, match="deadline"):
        brain(Post(text_answer(GOOD)), deadline=0.0).reply("s", "u")


def test_seconds_and_real_tokens_are_kept():
    b = brain(Post(text_answer(GOOD)))
    b.reply("s", "u")
    assert b.last["input_tokens"] == 1200
    assert b.last["output_tokens"] == 80
    assert b.last["seconds"] >= 0


def test_the_fake_brain_replays_and_records():
    fake = FakeBrain(GOOD, BrainError("down"))
    assert fake.reply("sys", "user") == GOOD
    with pytest.raises(BrainError):
        fake.reply("sys2", "user2")
    assert fake.calls == [("sys", "user"), ("sys2", "user2")]
    with pytest.raises(BrainError, match="no more"):
        fake.reply("s", "u")


def test_the_fake_brain_returns_copies():
    fake = FakeBrain(GOOD)
    got = fake.reply("s", "u")
    got["steps"].clear()
    assert GOOD["steps"]
