"""The JSON API over the real server: replies, refusals with their status, identity and the gate."""

import http.client

from game.table.identity import NO_ID, Player

GUEST = {"Host": "guest.localhost:8800", "X-Client": "c-7f3a"}
GATE = {"X-Gate-Key": "k3y", "X-Gate-User-Id": "google:17", "X-Gate-User-Name": "Dana%20B"}


def test_a_command_goes_to_the_table_and_replies_ok(running):
    status, reply = running.json("/api/claim", {"hero": "nina"}, GUEST)
    assert (status, reply) == (200, {"ok": True, "v": 3})
    assert running.table.calls[-1] == ("command", Player("c-7f3a", ""), "claim", {"hero": "nina"})


def test_every_listed_kind_is_a_route(running):
    kinds = ["name", "claim", "unclaim", "begin", "new", "say", "walk", "attack", "travel", "end_turn", "heard"]
    for kind in [*kinds, "difficulty", "pause"]:
        assert running.json(f"/api/{kind}", {}, GUEST)[0] == 200, kind


def test_pause_goes_to_the_table_with_on_and_all(running):
    assert running.json("/api/pause", {"on": False, "all": True}, GUEST)[0] == 200
    assert running.table.calls[-1] == ("command", Player("c-7f3a", ""), "pause", {"on": False, "all": True})


def test_the_difficulty_goes_to_the_table_with_its_level(running):
    assert running.json("/api/difficulty", {"level": "easy"}, GUEST)[0] == 200
    assert running.table.calls[-1] == ("command", Player("c-7f3a", ""), "difficulty", {"level": "easy"})


def test_an_empty_body_is_an_empty_object(running):
    status, _, _ = running.request("/api/begin", b"", GUEST, method="POST")
    assert status == 200
    assert running.table.calls[-1][3] == {}


def test_a_refused_command_has_its_status_and_reason(running):
    status, reply = running.json("/api/say", {"seat": 1, "text": "now"}, GUEST)
    assert (status, reply) == (409, {"error": "The DM is thinking."})


def test_bad_json_and_a_non_object_body_are_400(running):
    assert running.request("/api/say", b"{nope", GUEST)[0] == 400
    assert running.json("/api/say", [1, 2], GUEST)[0] == 400


def test_an_unknown_route_is_404(running):
    assert running.json("/api/fly", {}, GUEST)[0] == 404
    assert running.request("/api/nothing", headers=GUEST)[0] == 404
    assert running.request("/no/such/file.js", headers=GUEST)[0] == 404


def test_an_exception_is_500_with_a_plain_reason(running, caplog):
    status, reply = running.json("/api/walk", {"seat": 1, "trip": "bug"}, GUEST)
    assert (status, reply) == (500, {"error": "The game tripped. Try again."})
    assert "a bug" in caplog.text


def test_an_os_error_of_the_table_is_a_500_too(running, caplog):
    for trip in ("disk", "net"):
        status, reply = running.json("/api/new", {"trip": trip}, {"Host": "localhost:8800"})
        assert (status, reply) == (500, {"error": "The game tripped. Try again."}), trip
    assert "saves/current.json" in caplog.text and "groq down" in caplog.text
    assert running.json("/api/talk?seat=1&ext=ogg", b"x", GUEST)[0] == 500


def test_a_body_over_25_mb_is_refused_unread(running):
    conn = http.client.HTTPConnection("127.0.0.1", running.server.server_address[1], timeout=5)
    conn.putrequest("POST", "/api/say")
    conn.putheader("X-Client", "c-1")
    conn.putheader("Content-Length", str(26_000_000))
    conn.endheaders()
    resp = conn.getresponse()
    assert resp.status == 413
    conn.close()


def test_me_and_state(running):
    assert running.json("/api/me", headers={"Host": "localhost:8800"}) == (200, {"id": "host", "name": ""})
    assert running.json("/api/state", headers=GUEST) == (200, {"v": 1, "seq": 5})


def test_localhost_guest_localhost_and_a_client_query(running):
    running.json("/api/name", {"name": "R"}, {"Host": "localhost:8800", "X-Client": "c-1"})
    running.json("/api/name", {"name": "N"}, GUEST)
    running.json("/api/name?client=c-q", {"name": "Q"}, {"Host": "guest.localhost:8800"})
    assert running.table.players()[-3:] == [Player("host", ""), Player("c-7f3a", ""), Player("c-q", "")]


def test_nobody_is_refused_on_the_api_but_gets_the_page(running):
    nobody = {"Host": "guest.localhost:8800"}
    assert running.json("/api/state", headers=nobody) == (403, {"error": NO_ID})
    assert running.json("/api/say", {"seat": 1, "text": "hi"}, nobody) == (403, {"error": NO_ID})
    assert running.request("/events", headers=nobody)[0] == 403
    assert running.request("/", headers=nobody)[0] == 200


def test_the_page_and_content_guard(running):
    status, headers, body = running.request("/", headers=GUEST)
    assert (status, body) == (200, b"<html>dm</html>")
    assert headers["Cache-Control"] == "no-store"
    assert running.request("/content/catalog/figures.json", headers=GUEST)[0] == 200
    assert running.request("/content/worlds/dd/world.json", headers=GUEST)[0] == 404


def test_audio_waits_on_the_table(running):
    status, headers, body = running.request("/audio/g-1/12.wav", headers=GUEST)
    assert (status, body, headers["Content-Type"]) == (200, b"RIFF-wav", "audio/wav")
    assert headers["Cache-Control"] == "no-store"  # a new game may reuse the URL
    assert running.table.calls[-1] == ("audio", "g-1/12.wav", 40)
    assert running.request("/audio/g-1/13.wav", headers=GUEST)[0] == 404
    assert running.request("/audio/../12.wav", headers=GUEST)[0] == 404


def test_a_sentence_clip_of_a_line_is_served_too(running):
    running.request("/audio/g-1/12-1.wav", headers=GUEST)
    assert running.table.calls[-1] == ("audio", "g-1/12-1.wav", 40)
    assert running.request("/audio/g-1/12-x.wav", headers=GUEST)[0] == 404


def test_talk_sends_raw_audio_for_a_seat(running):
    status, reply = running.json("/api/talk?seat=2&ext=webm", b"\x1a\x45audio", GUEST)
    assert (status, reply) == (200, {"ok": True, "text": "I open the door"})
    assert running.table.calls[-1] == ("transcribe", Player("c-7f3a", ""), 2, b"\x1a\x45audio", "webm")


def test_talk_needs_a_seat_and_a_known_type(running):
    assert running.json("/api/talk?ext=webm", b"x", GUEST)[0] == 400
    assert running.json("/api/talk?seat=two&ext=webm", b"x", GUEST)[0] == 400
    assert running.json("/api/talk?seat=1&ext=exe", b"x", GUEST)[0] == 400


def test_on_the_hub_an_outsider_gets_403_everywhere(gated):
    outsider = {"Host": "dnd.example", "X-Client": "c-1"}
    for path in ("/", "/api/me", "/api/state", "/events", "/content/catalog/figures.json"):
        assert gated.request(path, headers=outsider)[0] == 403, path
    assert gated.json("/api/say", {"seat": 1}, outsider)[0] == 403


def test_on_the_hub_a_gate_user_and_this_mac_get_in(gated):
    assert gated.json("/api/me", headers={"Host": "dnd.example", **GATE}) == (
        200,
        {"id": "gate:google:17", "name": "Dana B"},
    )
    assert gated.request("/", headers={"Host": "localhost:8800"})[0] == 200
