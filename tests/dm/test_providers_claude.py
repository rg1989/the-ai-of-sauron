"""The Claude provider (Anthropic Messages API), against a scripted HTTP stand-in: the request it sends, the reply it
parses, a refusal, an unparsable reply, a timeout. Built from the documentation; never called for real."""

import json

import pytest

from game.dm.providers import claude
from game.dm.providers.base import BrainError
from tests.dm.test_providers_fakes import GOOD, Post, http_error


def answer(obj=GOOD, stop="end_turn"):
    text = json.dumps(obj)
    return {
        "content": [{"type": "text", "text": text}],
        "stop_reason": stop,
        "usage": {"input_tokens": 900, "output_tokens": 60, "cache_read_input_tokens": 0},
    }


def ask(post, model="claude-sonnet-5-5", **more):
    return claude.ClaudeAsker(key="test-key", model=model, post=post, pause=0, **more)


def test_the_request_goes_to_anthropic_with_the_key_and_the_version():
    post = Post(answer())
    assert ask(post).reply("SYSTEM", "USER") == GOOD
    call = post.calls[0]
    assert call["url"] == "https://api.anthropic.com/v1/messages"
    assert call["headers"]["x-api-key"] == "test-key"
    assert call["headers"]["anthropic-version"] == "2026-10-21"
    assert "Authorization" not in call["headers"]
    body = call["body"]
    assert body["model"] == "claude-sonnet-5-5"
    assert body["system"] == [{"type": "text", "text": "SYSTEM", "cache_control": {"type": "ephemeral"}}]
    assert body["messages"][0] == {"role": "user", "content": body["messages"][0]["content"]}
    assert body["messages"][0]["content"].startswith("USER")
    assert "JSON object" in body["messages"][0]["content"]
    assert "temperature" not in body and "tools" not in body


def test_sonnet_turns_thinking_off_the_way_it_accepts_and_asks_for_low_effort():
    body = _body("claude-sonnet-5-5")
    assert body["thinking"] == {"type": "between_tools"}
    assert body["output_config"] == {"effort": "low"}


def test_haiku_turns_thinking_off_with_disabled():
    body = _body("claude-haiku-5-5")
    assert body["thinking"] == {"type": "disabled"}
    assert body["output_config"] == {"effort": "low"}


@pytest.mark.parametrize("model", ["claude-opus-5-5", "claude-fable-5-2"])
def test_opus_and_fable_never_send_a_thinking_setting_they_refuse(model):
    body = _body(model)
    assert "thinking" not in body
    assert body["output_config"] == {"effort": "low"}
    assert body["max_tokens"] >= 16000  # thinking stays on: room for it and for the reply


def test_an_unknown_model_gets_no_thinking_or_effort_field():
    body = _body("claude-some-later-model")
    assert "thinking" not in body and "output_config" not in body


@pytest.mark.parametrize("model", ["claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-2"])
def test_the_server_side_fallback_is_asked_for_where_it_exists(model):
    post = Post(answer())
    ask(post, model=model).reply("s", "u")
    assert post.calls[0]["headers"]["anthropic-beta"] == "server-side-fallback-2026-07-01"
    assert post.calls[0]["body"]["fallbacks"] == "default"


def test_haiku_has_no_server_side_fallback():
    post = Post(answer())
    ask(post, model="claude-haiku-5-5").reply("s", "u")
    assert "anthropic-beta" not in post.calls[0]["headers"]
    assert "fallbacks" not in post.calls[0]["body"]


def test_a_fallback_block_before_the_text_is_ignored():
    found = answer()
    found["content"].insert(0, {"type": "fallback", "from": {"model": "a"}, "to": {"model": "b"}})
    assert ask(Post(found)).reply("s", "u") == GOOD


def test_a_refusal_is_a_brain_error_and_is_not_asked_again():
    refused = {"content": [], "stop_reason": "refusal", "stop_details": {"category": "cyber"}, "usage": {}}
    post = Post(refused, answer())
    with pytest.raises(BrainError, match="declined"):
        ask(post).reply("s", "u")
    assert len(post.calls) == 1


def test_an_unparsable_reply_is_asked_once_more():
    prose = {"content": [{"type": "text", "text": "Once upon a time"}], "stop_reason": "end_turn", "usage": {}}
    assert ask(Post(prose, answer())).reply("s", "u") == GOOD
    with pytest.raises(BrainError, match="no JSON object"):
        ask(Post(prose, prose)).reply("s", "u")


def test_a_timeout_is_tried_once_more_then_given_up():
    assert ask(Post(TimeoutError(), answer())).reply("s", "u") == GOOD
    with pytest.raises(BrainError):
        ask(Post(TimeoutError(), TimeoutError())).reply("s", "u")


def test_a_bad_key_is_not_retried():
    post = Post(http_error(401), answer())
    with pytest.raises(BrainError, match="401"):
        ask(post).reply("s", "u")
    assert len(post.calls) == 1


def test_no_key_is_a_brain_error_without_a_call():
    post = Post()
    with pytest.raises(BrainError, match="ANTHROPIC_API_KEY"):
        claude.ClaudeAsker(key="", model="claude-sonnet-5-5", post=post).reply("s", "u")
    assert post.calls == []


def test_the_tokens_are_read_from_usage():
    asker = ask(Post(answer()))
    asker.reply("s", "u")
    assert asker.last["input_tokens"] == 900 and asker.last["output_tokens"] == 60


def _body(model):
    post = Post(answer())
    ask(post, model=model).reply("s", "u")
    return post.calls[0]["body"]
