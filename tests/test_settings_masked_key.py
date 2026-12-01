"""The host can tell which key is set: the settings view shows a key as its first four and last four characters and
says where it comes from (the owner, 2026-11-16: "I want to be able to know that I have a key set for a certain
provider, for example, by showing that a masked key with just the few of the beginning and last values in the UI").
The whole key still never leaves the server, and a short key shows no character at all."""

import json

from game.settings import mask
from tests.test_settings_api import parts  # noqa: F401 - the fixture


def test_a_long_key_shows_its_first_four_and_last_four_characters():
    assert mask("sk-test-0123456789abcdef") == "sk-t…cdef"


def test_a_short_key_shows_no_character_and_no_key_shows_nothing():
    assert mask("short-key12") == "••••"  # eleven characters: four and four would give most of it away
    assert mask("abcdefghijkl") == "abcd…ijkl"  # twelve is the least that shows any
    assert mask("") == ""


def test_the_hosts_view_shows_each_set_key_masked_and_where_it_comes_from(parts):  # noqa: F811
    api = parts[0]
    view = api.change("host", {"brain": {"provider": {"id": "claude", "key": "test-claude-secret"}}})
    shown = {p["id"]: (p["key"], p["shown"], p["from"]) for p in view["brain"]["providers"]}
    assert shown["claude"] == ("set", "test…cret", "typed here")
    assert shown["glm"] == ("set", "test…cret", "the environment")  # ZAI_API_KEY of the test environment
    assert shown["openai"] == ("not set", "", "")
    eleven = next(e for e in view["voice"]["engines"] if e["id"] == "elevenlabs")
    assert (eleven["key"], eleven["shown"], eleven["from"]) == ("set", "test…cret", "the environment")
    kokoro = next(e for e in view["voice"]["engines"] if e["id"] == "kokoro")
    assert "shown" not in kokoro and "from" not in kokoro


def test_the_view_still_never_holds_a_whole_key(parts):  # noqa: F811
    api = parts[0]
    view = api.change("host", {"brain": {"provider": {"id": "claude", "key": "test-claude-secret"}}})
    text = json.dumps(view, ensure_ascii=False)
    for secret in ("test-claude-secret", "test-zai-secret", "test-eleven-secret", "claude-secret", "-secret"):
        assert secret not in text


def test_a_guest_still_sees_nothing_of_any_key(parts):  # noqa: F811
    assert parts[0].view("guest") == {"host": False}
