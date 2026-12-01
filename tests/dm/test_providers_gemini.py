"""The Gemini provider (generateContent with a JSON reply), against a scripted HTTP stand-in."""

import json

import pytest

from game.dm.providers import gemini
from game.dm.providers.base import BrainError
from tests.dm.test_providers_fakes import GOOD, Post, http_error


def answer(obj=GOOD, finish="STOP"):
    parts = [{"text": "thinking about it", "thought": True}, {"text": json.dumps(obj)}]
    return {
        "candidates": [{"content": {"role": "model", "parts": parts}, "finishReason": finish}],
        "usageMetadata": {"promptTokenCount": 700, "candidatesTokenCount": 40, "cachedContentTokenCount": 0},
    }


def ask(post, model="gemini-3.8-flash"):
    return gemini.GeminiAsker(key="test-key", model=model, post=post, pause=0)


def test_the_request_is_a_generate_content_call_that_wants_json():
    post = Post(answer())
    assert ask(post).reply("SYSTEM", "USER") == GOOD
    call = post.calls[0]
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent"
    assert call["url"] == url
    assert call["headers"]["x-goog-api-key"] == "test-key"
    assert "key=" not in call["url"]  # the key never goes into the address
    body = call["body"]
    assert body["systemInstruction"] == {"parts": [{"text": "SYSTEM"}]}
    assert body["contents"][0]["role"] == "user"
    assert body["contents"][0]["parts"][0]["text"].startswith("USER")
    config = body["generationConfig"]
    assert config["responseMimeType"] == "application/json"
    assert config["maxOutputTokens"] >= 4000
    assert config["thinkingConfig"] == {"thinkingLevel": "low"}


def test_the_model_name_is_quoted_into_the_address():
    post = Post(answer())
    ask(post, model="tuned/my model").reply("s", "u")
    assert "/models/tuned%2Fmy%20model:generateContent" in post.calls[0]["url"]


def test_a_blocked_prompt_is_a_brain_error_and_not_asked_again():
    post = Post({"promptFeedback": {"blockReason": "SAFETY"}}, answer())
    with pytest.raises(BrainError, match="declined"):
        ask(post).reply("s", "u")
    assert len(post.calls) == 1


def test_a_safety_stop_is_a_refusal():
    with pytest.raises(BrainError, match="declined"):
        ask(Post(answer(finish="SAFETY"))).reply("s", "u")


def test_an_unparsable_reply_is_asked_once_more():
    prose = answer()
    prose["candidates"][0]["content"]["parts"] = [{"text": "Once upon a time"}]
    assert ask(Post(prose, answer())).reply("s", "u") == GOOD
    with pytest.raises(BrainError, match="no JSON object"):
        ask(Post(prose, prose)).reply("s", "u")


def test_no_candidates_is_asked_once_more():
    assert ask(Post({"candidates": []}, answer())).reply("s", "u") == GOOD


def test_a_timeout_and_a_503_are_tried_once_more():
    assert ask(Post(TimeoutError(), answer())).reply("s", "u") == GOOD
    assert ask(Post(http_error(503), answer())).reply("s", "u") == GOOD


def test_no_key_is_a_brain_error():
    with pytest.raises(BrainError, match="GEMINI_API_KEY"):
        gemini.GeminiAsker(key="", model="m", post=Post()).reply("s", "u")


def test_the_tokens_are_read_from_usage_metadata():
    asker = ask(Post(answer()))
    asker.reply("s", "u")
    assert asker.last["input_tokens"] == 700 and asker.last["output_tokens"] == 40


def test_the_thinking_tokens_count_as_output():
    thought = answer()
    thought["usageMetadata"]["thoughtsTokenCount"] = 120
    asker = ask(Post(thought))
    asker.reply("s", "u")
    assert asker.last["output_tokens"] == 160
