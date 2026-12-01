"""The OpenAI provider (Chat Completions) and the Custom one (any OpenAI-compatible address: Ollama, LM Studio,
OpenRouter), against a scripted HTTP stand-in. Built from the documentation; never called for real."""

import json

import pytest

from game.dm.providers import openai
from game.dm.providers.base import BrainError
from tests.dm.test_providers_fakes import GOOD, Post, http_error


def answer(obj=GOOD, finish="stop", refusal=None):
    content = json.dumps(obj) if obj is not None else None
    message = {"role": "assistant", "content": content, "refusal": refusal}
    return {
        "choices": [{"index": 0, "message": message, "finish_reason": finish}],
        "usage": {"prompt_tokens": 800, "completion_tokens": 50, "prompt_tokens_details": {"cached_tokens": 100}},
    }


def ask(post, **more):
    return openai.OpenAIAsker(key="test-key", model="gpt-6.1-terra", post=post, pause=0, **more)


def custom(post, address="http://localhost:11434/v1", key=""):
    return openai.CustomAsker(key=key, model="llama-local", address=address, post=post, pause=0)


def test_the_request_is_a_chat_completion_in_json_mode():
    post = Post(answer())
    assert ask(post).reply("SYSTEM", "USER") == GOOD
    call = post.calls[0]
    assert call["url"] == "https://api.openai.com/v1/chat/completions"
    assert call["headers"]["Authorization"] == "Bearer test-key"
    body = call["body"]
    assert body["model"] == "gpt-6.1-terra"
    assert body["messages"][0] == {"role": "system", "content": "SYSTEM"}
    assert body["messages"][1]["role"] == "user" and body["messages"][1]["content"].startswith("USER")
    assert "JSON" in body["messages"][1]["content"]  # JSON mode needs the word in a message
    assert body["response_format"] == {"type": "json_object"}
    assert body["max_completion_tokens"] >= 4000
    assert "max_tokens" not in body


def test_a_refusal_is_a_brain_error_and_is_not_asked_again():
    post = Post(answer(obj=None, refusal="I can't help with that."), answer())
    with pytest.raises(BrainError, match="declined"):
        ask(post).reply("s", "u")
    assert len(post.calls) == 1


def test_a_content_filter_stop_is_a_refusal():
    with pytest.raises(BrainError, match="declined"):
        ask(Post(answer(obj=None, finish="content_filter"))).reply("s", "u")


def test_an_unparsable_reply_is_asked_once_more():
    prose = answer()
    prose["choices"][0]["message"]["content"] = "Once upon a time"
    assert ask(Post(prose, answer())).reply("s", "u") == GOOD
    with pytest.raises(BrainError, match="no JSON object"):
        ask(Post(prose, prose)).reply("s", "u")


def test_no_choices_is_unparsable_and_asked_once_more():
    assert ask(Post({"choices": []}, answer())).reply("s", "u") == GOOD


def test_a_timeout_and_a_429_are_tried_once_more():
    assert ask(Post(TimeoutError(), answer())).reply("s", "u") == GOOD
    assert ask(Post(http_error(429), answer())).reply("s", "u") == GOOD


def test_no_key_is_a_brain_error():
    with pytest.raises(BrainError, match="OPENAI_API_KEY"):
        openai.OpenAIAsker(key="", model="m", post=Post()).reply("s", "u")


def test_the_tokens_are_read_from_usage():
    asker = ask(Post(answer()))
    asker.reply("s", "u")
    assert asker.last["input_tokens"] == 800
    assert asker.last["output_tokens"] == 50
    assert asker.last["cached_tokens"] == 100


def test_custom_posts_to_its_own_address_with_no_key():
    post = Post(answer())
    assert custom(post).reply("s", "u") == GOOD
    call = post.calls[0]
    assert call["url"] == "http://localhost:11434/v1/chat/completions"
    assert "Authorization" not in call["headers"]


def test_custom_sends_its_key_when_it_has_one():
    post = Post(answer())
    custom(post, address="https://openrouter.ai/api/v1/", key="test-key").reply("s", "u")
    assert post.calls[0]["url"] == "https://openrouter.ai/api/v1/chat/completions"
    assert post.calls[0]["headers"]["Authorization"] == "Bearer test-key"


def test_custom_keeps_an_address_that_already_names_the_route():
    post = Post(answer())
    custom(post, address="http://localhost:1234/v1/chat/completions").reply("s", "u")
    assert post.calls[0]["url"] == "http://localhost:1234/v1/chat/completions"


def test_custom_asks_in_the_plainest_form_every_server_takes():
    post = Post(answer())
    custom(post).reply("s", "u")
    body = post.calls[0]["body"]
    assert "response_format" not in body  # LM Studio takes only json_schema; plain JSON is checked by reply.py
    assert body["max_tokens"] >= 4000 and "max_completion_tokens" not in body


def test_custom_without_an_address_is_a_brain_error():
    with pytest.raises(BrainError, match="address"):
        custom(Post(), address="").reply("s", "u")
