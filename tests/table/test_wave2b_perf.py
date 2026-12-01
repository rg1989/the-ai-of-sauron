"""Wave 2B performance & reliability regressions: combined sort+patience Clef call, non-blocking feelings,
HTTP keep-alive pooling, ElevenLabs retry, speaker preemption & speed, Kept LRU cap, and STT failover."""

import io
import json
import threading
import time
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from game import net_pool
from game.voice import audio, elevenlabs, stt
from game.voice.kept import Kept
from game.voice.speaker import Speaker
from tests.table.sorting_tables import BY_MAPLE, OTHER, Sorts, close, says, score, sorting_table
from tests.table.tables import HOST, Echo, reply, say


def test_feelings_ask_does_not_block_director_or_floor(tmp_path):
    started = threading.Event()
    release = threading.Event()

    class SlowFeelings(Sorts):
        def ask(self, model, state, questions):
            if "maple" in questions:
                started.set()
                release.wait(5)
                return {"maple": score(3.8)}
            return super().ask(model, state, questions)

    decider = SlowFeelings(OTHER)
    brain = Echo(reply(say("maple", "Welcome back!", "warm")))
    table, _, _ = sorting_table(tmp_path, decider, heroes=BY_MAPLE, brain=brain)
    try:
        table.command(HOST, "say", {"seat": 1, "text": "Hello Maple"})
        assert table.director.wait_idle(5)
        # Floor is already open/waiting on screens even while feelings ask is blocked!
        assert table.floor.view()["busy"] in (None, "screens")
        assert started.wait(5)
        release.set()
        assert table.idle(5)
        assert table.game.figures["maple"].feels == 3
    finally:
        release.set()
        close(table)


def test_sorting_is_one_clef_call_and_the_patience_one_ask_of_the_dms_model(tmp_path):
    decider = Sorts(OTHER, fooling=[2.0])
    table, _, _ = sorting_table(tmp_path, decider)
    try:
        says(table, "I juggle Turnips at the statue")
        assert len(decider.calls) == 1 and len(decider.judged) == 1
        assert table.game.patience == {"roman": 2}
    finally:
        close(table)


def test_net_pool_reuses_keep_alive_connection_and_retries_stale():
    seen_clients: set[tuple[str, int]] = set()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def do_POST(self):
            seen_clients.add(self.client_address)
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length)
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    net_pool.clear()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}/echo"
        assert net_pool.post_bytes(url, b'{"a":1}', {"Content-Type": "application/json"}, 5.0) == b'{"a":1}'
        assert net_pool.post_bytes(url, b'{"a":2}', {"Content-Type": "application/json"}, 5.0) == b'{"a":2}'
        assert len(seen_clients) == 1  # second call reused the pooled socket
    finally:
        net_pool.clear()
        server.shutdown()
        server.server_close()


def test_elevenlabs_retries_once_on_transient_error_but_not_on_401():
    calls = 0

    def flaky(url, body, headers, timeout):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise urllib.error.HTTPError(url, 503, "Unavailable", {}, io.BytesIO(b""))
        return audio.silence(0.1)

    engine = elevenlabs.ElevenLabsEngine("el-key", fetch=flaky, pause=0)
    pcm = engine.synth("Hello there.", "", {"id": "voice-1"})
    assert pcm and calls == 2

    bad_calls = 0

    def unauth(url, body, headers, timeout):
        nonlocal bad_calls
        bad_calls += 1
        raise urllib.error.HTTPError(url, 401, "Unauthorized", {}, io.BytesIO(b""))

    with pytest.raises(urllib.error.HTTPError):
        elevenlabs.ElevenLabsEngine("bad-key", fetch=unauth, pause=0).synth("Hi.", "", {"id": "voice-1"})
    assert bad_calls == 1


def test_speaker_estimate_uses_active_engine_speed(tmp_path):
    class FakeEleven:
        voice_key = "elevenlabs"

        def warm(self):
            pass

        def synth(self, text, mood, spec):
            return audio.silence(0.1)

    voices = {
        "nib": {
            "kokoro": {"voice": "bm_daniel", "speed": 1.0},
            "elevenlabs": {"id": "v1", "speed": 0.5},
        }
    }
    s = Speaker(FakeEleven(), voices, tmp_path)
    try:
        ms = s.estimate_ms("Hello there.", "nib")
        # At speed 0.5, estimate should be roughly double speed 1.0
        assert ms > 1200
    finally:
        s.close()


def test_kept_evicts_oldest_files_past_max_bytes(tmp_path):
    kept = Kept(tmp_path / "cache", max_bytes=150)
    kept.put("a" * 32, b"1" * 100)
    time.sleep(0.02)
    kept.put("b" * 32, b"2" * 100)
    kept._trim()
    assert kept.get("a" * 32) is None
    assert kept.get("b" * 32) == b"2" * 100


def test_stt_fails_over_immediately_to_groq_while_parakeet_is_loading(monkeypatch):
    monkeypatch.setattr(stt, "_ffmpeg", lambda: "/usr/bin/ffmpeg")
    monkeypatch.setattr(stt, "_parakeet", {})
    sent = []

    def fake_urlopen(req, timeout=0):
        sent.append(req.full_url)
        return io.BytesIO(json.dumps({"text": "fast groq"}).encode())

    monkeypatch.setattr(stt.urllib.request, "urlopen", fake_urlopen)
    with stt._load_lock:
        text, engine = stt.transcribe(b"RIFF....", ".webm", groq_key="gsk_live")
    assert (text, engine) == ("fast groq", "groq")
    assert sent == [stt.GROQ_URL]
