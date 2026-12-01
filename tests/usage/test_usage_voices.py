"""The Voices row of the Usage tab (game/usage/voices.py VoiceBalance): ElevenLabs' characters left, read with the
stored key and kept 60 s; no key, a key that may not read the account, or no answer say so in plain words. The key
never shows in a row, whatever ElevenLabs answers."""

import json
import urllib.error

from game.usage.voices import KEEP, NO_ANSWER, NO_KEY, NO_PERMISSION, VoiceBalance

KEY = "the-test-key"  # plain words: a secret scanner must not take it for a real key
FOUND = {"used": 61_800, "limit": 100_000, "resets": "2026-11-30T00:53:20Z", "plan": "creator"}


class Read:
    def __init__(self, *answers):
        self.answers = list(answers)
        self.keys = []

    def __call__(self, key):
        self.keys.append(key)
        answer = self.answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return dict(answer)


class Clock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now


def balance(read, key=KEY):
    clock = Clock()
    holder = {"key": key}
    return VoiceBalance(lambda: holder["key"], read=read, clock=clock), clock, holder


def http_error(code):
    return urllib.error.HTTPError(f"https://api.elevenlabs.io/x?k={KEY}", code, f"denied {KEY}", {}, None)


def test_the_row_is_the_plans_numbers_in_characters():
    row, _, _ = balance(Read(FOUND))
    assert row.view() == {**FOUND, "unit": "characters"}


def test_no_key_says_so_and_reads_nothing():
    read = Read()
    row, _, _ = balance(read, key="")
    assert row.view() == {"off": NO_KEY}
    assert NO_KEY == "No ElevenLabs key is set."
    assert read.keys == []


def test_a_key_without_the_permission_says_so():
    for code in (401, 403):
        row, _, _ = balance(Read(http_error(code)))
        view = row.view()
        assert view == {"off": NO_PERMISSION}
        assert KEY not in json.dumps(view)


def test_no_answer_says_so():
    for error in (urllib.error.URLError("down"), TimeoutError(), ValueError("no numbers"), http_error(500)):
        row, _, _ = balance(Read(error))
        assert row.view() == {"off": NO_ANSWER}


def test_a_read_is_kept_for_60_seconds_then_read_again():
    read = Read(FOUND, {**FOUND, "used": 70_000})
    row, clock, _ = balance(read)
    row.view()
    clock.now += KEEP - 1
    assert row.view()["used"] == 61_800
    assert len(read.keys) == 1
    clock.now += 2
    assert row.view()["used"] == 70_000
    assert len(read.keys) == 2
    assert KEEP == 60


def test_a_failure_is_kept_too_so_a_broken_key_is_not_asked_again_and_again():
    read = Read(http_error(401), FOUND)
    row, clock, _ = balance(read)
    row.view()
    row.view()
    assert len(read.keys) == 1
    clock.now += KEEP + 1
    assert row.view()["used"] == 61_800


def test_a_new_key_is_read_at_once():
    read = Read(http_error(401), FOUND)
    row, _, holder = balance(read)
    assert row.view() == {"off": NO_PERMISSION}
    holder["key"] = "sk_live_another_key_99999"
    assert row.view()["used"] == 61_800
