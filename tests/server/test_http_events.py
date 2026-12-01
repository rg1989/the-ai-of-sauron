"""The event stream over the real server: hello, beats, pings, and the end of a stream."""

import json

from game.table.identity import Player

GUEST = {"Host": "guest.localhost:8800"}


def test_hello_then_a_beat(running):
    with running.open_events("?client=c-2", GUEST) as resp:
        assert resp.headers["Content-Type"] == "text/event-stream"
        assert resp.headers["Cache-Control"] == "no-store"
        name, data = running.next_event(resp)
        assert name == "hello"
        hello = json.loads(data)
        assert hello["me"] == {"id": "c-2", "name": ""} and hello["state"]["seq"] == 5
        running.table.publish({"seq": 6, "v": 2, "kind": "cue", "cue": "hit", "who": "nib"})
        name, data = running.next_event(resp)
        assert name == "beat" and json.loads(data)["cue"] == "hit"
    assert running.table.calls[0] == ("hello", Player("c-2", ""))


def test_a_beat_the_hello_already_holds_is_not_sent_twice(running):
    running.table.early = [{"seq": 5, "kind": "cue", "cue": "old"}, {"seq": 6, "kind": "cue", "cue": "new"}]
    with running.open_events("?client=c-2", GUEST) as resp:
        assert running.next_event(resp)[0] == "hello"
        name, data = running.next_event(resp)
        assert name == "beat" and json.loads(data)["cue"] == "new"


def test_a_quiet_stream_is_pinged(running):
    with running.open_events("?client=c-2", GUEST) as resp:
        running.next_event(resp)
        assert running.next_event(resp)[0] == ": ping"


def test_a_closed_screen_is_unsubscribed(running):
    resp = running.open_events("?client=c-2", GUEST)
    running.next_event(resp)
    resp.close()
    assert running.table.unsubscribed.wait(5)
    assert running.table.queues == []


def test_none_on_the_queue_ends_the_stream(running):
    with running.open_events("?client=c-2", GUEST) as resp:
        running.next_event(resp)
        running.table.publish(None)
        assert running.table.unsubscribed.wait(5)
        assert resp.read() == b""


def test_the_host_streams_without_a_client_id(running):
    with running.open_events("", {"Host": "localhost:8800"}) as resp:
        name, data = running.next_event(resp)
        assert name == "hello" and json.loads(data)["me"]["id"] == "host"


def test_a_closed_screen_is_found_long_before_the_next_ping(server_with):
    live = server_with(ping=30.0)
    resp = live.open_events("?client=c-2", GUEST)
    live.next_event(resp)
    resp.close()
    assert live.table.unsubscribed.wait(3)  # the host takes the seat 10 s after this, not 10 to 40 s
