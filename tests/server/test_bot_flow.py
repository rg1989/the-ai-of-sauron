"""The playthrough bot (tools/playthrough/bot.py) from a fresh server: the menu first, then the host makes a game of
the Runaway Bestiary (docs/SPEC.md section 5b). Multiplayer: both take a hero and the host begins. Solo: the guest is
told it is a solo game and watches; the host takes two heroes. The real table behind the real HTTP server."""

import threading

import pytest

from game.config import Config
from game.server.http import serve
from tests.table.tables import STORY, close, make_table
from tools.playthrough.bot import Bot


@pytest.fixture
def bots(tmp_path):
    table = make_table(tmp_path, mode=None)
    config = Config.from_env({"DM_PORT": "0", "VOICE": "off"})
    httpd = serve(table, config, ping=1.0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    port = httpd.server_address[1]
    host = Bot(port).start()
    guest = Bot(port, guest=True, client="guest-1").start()
    yield host, guest, port
    assert table.idle(20)  # the opening's beats are all sent (and heard) before the server goes
    host.stop()
    guest.stop()
    httpd.shutdown()
    httpd.server_close()
    close(table)


def test_a_fresh_server_greets_both_bots_with_the_menu(bots):
    host, guest, _ = bots
    assert host.hello["state"]["phase"] == "menu" and guest.hello["state"]["phase"] == "menu"
    assert [c["id"] for c in host.get_state()["campaigns"]] == [STORY]


def test_multiplayer_the_host_makes_the_game_both_take_a_hero_and_the_host_begins(bots):
    host, guest, port = bots
    assert guest.new(STORY, "multiplayer")[0] == 403
    assert host.new(STORY, "multiplayer")[0] == 200
    state = host.get_state()
    assert state["phase"] == "lobby" and state["mode"] == "multiplayer"
    assert state["invite"]["here"] == f"http://guest.localhost:{port}"
    assert host.claim("roman")[0] == 200 and guest.claim("nina")[0] == 200
    status, body = host.begin()
    assert status == 200
    assert host.wait_floor_open(20, after_v=body["v"])
    assert host.seat() == 1 and guest.seat() == 2


def test_solo_the_guest_watches_and_the_host_takes_two_heroes(bots):
    host, guest, _ = bots
    assert host.new(STORY, "solo")[0] == 200
    status, body = guest.claim("nina")
    assert status == 403 and "solo" in body["error"]
    assert host.claim("roman")[0] == 200 and host.claim("nina")[0] == 200
    status, body = host.begin()
    assert status == 200
    assert host.wait_floor_open(20, after_v=body["v"])


def test_the_host_goes_back_to_the_menu_from_a_lobby(bots):
    host, guest, _ = bots
    host.new(STORY, "multiplayer")
    assert guest.menu()[0] == 403
    assert host.menu()[0] == 200
    assert host.get_state()["phase"] == "menu"
