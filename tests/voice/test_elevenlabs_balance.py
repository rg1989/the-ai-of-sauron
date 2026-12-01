"""The ElevenLabs balance read (game/voice/elevenlabs.py balance): GET /v1/user/subscription with the xi-api-key
header, a free read that spends no characters; the fields are ElevenLabs' (character_count, character_limit,
next_character_count_reset_unix, tier), read on 2026-11-18 from elevenlabs.io/docs/api-reference/user/subscription."""

import pytest

from game.voice import elevenlabs

ANSWER = {
    "tier": "creator",
    "character_count": 61_800,
    "character_limit": 100_000,
    "next_character_count_reset_unix": 1_796_000_000,
    "status": "active",
}


class Get:
    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls = []

    def __call__(self, url, headers, timeout):
        self.calls.append({"url": url, "headers": headers, "timeout": timeout})
        answer = self.answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return answer


def test_the_balance_is_read_from_the_subscription_endpoint_with_the_key_in_a_header():
    get = Get(ANSWER)
    found = elevenlabs.balance("test-key", get=get)
    assert found == {"used": 61_800, "limit": 100_000, "resets": "2026-11-30T00:53:20Z", "plan": "creator"}
    call = get.calls[0]
    assert call["url"] == "https://api.elevenlabs.io/v1/user/subscription"
    assert call["headers"] == {"xi-api-key": "test-key"}
    assert "test-key" not in call["url"]
    assert 0 < call["timeout"] <= 10


def test_no_reset_time_reads_as_none():
    found = elevenlabs.balance("test-key", get=Get({**ANSWER, "next_character_count_reset_unix": None}))
    assert found["resets"] is None


@pytest.mark.parametrize("answer", [[], {"tier": "x"}, {**ANSWER, "character_limit": "lots"}])
def test_an_answer_without_the_numbers_is_an_error(answer):
    with pytest.raises(ValueError):
        elevenlabs.balance("test-key", get=Get(answer))


def test_no_key_is_never_sent():
    get = Get(ANSWER)
    with pytest.raises(RuntimeError):
        elevenlabs.balance("", get=get)
    assert get.calls == []
