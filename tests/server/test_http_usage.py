"""GET /api/usage (docs/contracts.md, SPEC 5b "Usage"): the host only. A guest, a seat's owner or a stranger gets
403 "Only the host can do that." and the usage object is never asked; with no usage object the route is 404. No
stored key's text is ever in the body (lesson R44: the host check is the table's, the same as /api/settings)."""

import json
import threading

import pytest

from game.config import Config
from game.decide.usage import Usage
from game.server.http import serve
from game.usage.gemini_spend import GeminiSpend
from game.usage.view import UsageView
from game.usage.voices import VoiceBalance
from tests.server.conftest import FakeTable, Running, make_root

HOST = {"Host": "localhost:8800"}
GUEST = {"Host": "guest.localhost:8800", "X-Client": "c-7f3a"}
FAKE_HOST = {"Host": "guest.localhost:8800", "X-Client": "host"}
KEYS = ("sk_eleven_0123456789abcdef", "AIzaGeminiKey0123456789", "cf-token-0123456789")
FOUND = {"used": 61_800, "limit": 100_000, "resets": "2026-11-30T00:53:20Z", "plan": "creator"}


class CountedUsage:
    def __init__(self, inner):
        self.inner = inner
        self.asked = 0

    def view(self):
        self.asked += 1
        return self.inner.view()


@pytest.fixture
def live(tmp_path):
    started = []

    def make(usage=None):
        config = Config.from_env({"DM_PORT": "0"}, root=make_root(tmp_path / "root"))
        server = serve(FakeTable(), config, ping=0.2, timeout=5.0, usage=usage)
        threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True).start()
        started.append(Running(server, server.RequestHandlerClass.table))
        return started[-1]

    yield make
    for running in started:
        running.server.shutdown()
        running.server.server_close()


def real_usage(tmp_path, read=lambda key: dict(FOUND)):
    voices = VoiceBalance(lambda: KEYS[0], read=read)
    real = UsageView(Usage(tmp_path / "d.json"), voices, GeminiSpend(tmp_path / "g.json"))
    return CountedUsage(real)


def test_the_host_reads_the_three_rows(live, tmp_path):
    usage = real_usage(tmp_path)
    status, body = live(usage).json("/api/usage", headers=HOST)
    assert status == 200
    assert set(body) == {"decisions", "voice", "gemini"}
    assert body["voice"]["used"] == 61_800
    assert body["gemini"]["counted"] is True


@pytest.mark.parametrize("headers", [GUEST, FAKE_HOST, {"Host": "guest.localhost:8800"}])
def test_anyone_but_the_host_is_refused_and_nothing_is_read(live, tmp_path, headers):
    usage = real_usage(tmp_path)
    status, body = live(usage).json("/api/usage", headers=headers)
    assert status == 403
    assert usage.asked == 0
    assert "used" not in json.dumps(body)


def test_a_guest_reads_the_hosts_words(live, tmp_path):
    status, body = live(real_usage(tmp_path)).json("/api/usage", headers=GUEST)
    assert (status, body) == (403, {"error": "Only the host can do that."})


def test_no_usage_object_is_not_found(live):
    status, _ = live(None).json("/api/usage", headers=HOST)
    assert status == 404


def test_no_key_text_is_ever_in_the_body(live, tmp_path):
    def leaky(key):
        raise RuntimeError(f"ElevenLabs refused {key}")

    for read in (lambda key: dict(FOUND), leaky):
        status, raw_headers, raw = live(real_usage(tmp_path, read)).request("/api/usage", headers=HOST)
        assert status == 200
        text = raw.decode()
        for key in KEYS:
            assert key not in text
            assert key[:8] not in text and key[-4:] not in text


def test_a_post_to_usage_is_not_a_route(live, tmp_path):
    status, _ = live(real_usage(tmp_path)).json("/api/usage", {"x": 1}, HOST)
    assert status == 404
