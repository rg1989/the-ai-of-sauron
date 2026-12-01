"""The playthrough bot (tools/playthrough/bot.py) against the real table behind the real HTTP server: two seats
(the host from localhost, a guest from guest.localhost with its own client id) join, take heroes and begin."""

import threading

import pytest

from game.config import Config
from game.server.http import serve
from tests.table.tables import close, make_table
from tools.playthrough import checks
from tools.playthrough.bot import Bot


@pytest.fixture
def server(tmp_path):
    table = make_table(tmp_path)
    config = Config.from_env({"DM_PORT": "0", "VOICE": "off"})
    httpd = serve(table, config, ping=1.0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield table, httpd.server_address[1]
    httpd.shutdown()
    httpd.server_close()
    close(table)


def test_two_bots_join_take_heroes_and_play_the_opening(server):
    table, port = server
    host = Bot(port).start()
    guest = Bot(port, guest=True, client="guest-1").start()
    try:
        assert host.hello["me"]["host"] is True and guest.me == "guest-1"
        host.name("Roman")
        guest.name("Nina")
        assert host.claim("roman")[0] == 200 and guest.claim("nina")[0] == 200
        status, body = host.begin()
        assert status == 200
        assert host.wait_floor_open(20, after_v=body["v"])
        assert guest.seat() == 2 and host.seat() == 1
        said = [b["by"] for b in host.beats if b["kind"] == "line"]
        assert said[:2] == ["narrator", "narrator"] and "professor" in said
        assert checks.all_checks(host.beats, guest.beats) == []
        status, body = guest.say("I wave", seat=1)
        assert status == 403 and body["error"] == "That is not your hero."
    finally:
        host.stop()
        guest.stop()


def test_one_line_shows_a_roll_a_line_and_a_cue():
    roll = {
        "seq": 7,
        "kind": "roll",
        "label": "Roman attacks Nib",
        "dice": [14],
        "bonus": 5,
        "total": 19,
        "against": "AC 12",
        "ok": True,
        "damage": 6,
        "what": "attack",
    }
    assert checks.one_line(roll) == "[7] roll Roman attacks Nib 14+5=19 vs AC 12 hit, 6 damage"
    assert checks.one_line({"seq": 8, "kind": "line", "by": "nib", "name": "Nib", "text": "Mine!"}) == "[8] Nib: Mine!"
    assert checks.one_line({"seq": 9, "kind": "cue", "cue": "hit", "who": "nib"}) == "[9] cue hit nib"
