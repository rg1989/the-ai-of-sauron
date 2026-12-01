"""The settings routes (docs/SPEC.md section 5b, the seam): serve(..., settings=obj) routes GET /api/settings,
POST /api/settings and POST /api/settings_test to obj.view / change / test with the request's player. Only the host
reaches the object: anyone else reads {"host": false} and is refused a change. With no settings object the host
reads {"host": true} and the POSTs are refused. Keys in a body are never written to a log."""

import logging

import pytest

from game.config import Config
from game.table.errors import Refused
from game.table.identity import Player
from game.table.invite import Address
from tests.server.conftest import FakeTable, make_root, start

HOST = {"Host": "localhost:8800"}
GUEST = {"Host": "guest.localhost:8800", "X-Client": "c-7f3a"}
VIEW = {"host": True, "brain": {"chosen": "glm", "providers": []}, "voice": {"chosen": "off", "engines": []}}


class FakeSettings:
    def __init__(self):
        self.calls: list[tuple] = []

    def view(self, player):
        self.calls.append(("view", player))
        return VIEW

    def change(self, player, args):
        self.calls.append(("change", player, args))
        if args.get("brain", {}).get("chosen") == "nobody":
            raise Refused(400, "There is no such brain.")
        return {**VIEW, "brain": {"chosen": args["brain"]["chosen"], "providers": []}}

    def test(self, player, args):
        self.calls.append(("test", player, args))
        return {"ok": True, "seconds": 0.4}


@pytest.fixture
def live(tmp_path):
    started = []

    def make(settings=None):
        config = Config.from_env({"DM_PORT": "0"}, root=make_root(tmp_path))
        started.append(start(FakeTable(), config, settings=settings))
        return started[-1]

    yield make
    for running in started:
        running.server.shutdown()
        running.server.server_close()


def test_the_host_reads_the_settings_view(live):
    settings = FakeSettings()
    running = live(settings)
    assert running.json("/api/settings", headers=HOST) == (200, VIEW)
    assert settings.calls == [("view", Player("host", ""))]


def test_a_guest_reads_only_that_they_are_not_the_host(live):
    settings = FakeSettings()
    running = live(settings)
    assert running.json("/api/settings", headers=GUEST) == (200, {"host": False})
    assert settings.calls == []


def test_the_host_changes_a_setting_and_gets_the_new_view(live):
    settings = FakeSettings()
    running = live(settings)
    status, reply = running.json("/api/settings", {"brain": {"chosen": "claude"}}, HOST)
    assert status == 200 and reply["ok"] is True and reply["brain"]["chosen"] == "claude"
    assert settings.calls == [("change", Player("host", ""), {"brain": {"chosen": "claude"}})]


def test_a_refusal_of_the_settings_has_its_status_and_reason(live):
    running = live(FakeSettings())
    status, reply = running.json("/api/settings", {"brain": {"chosen": "nobody"}}, HOST)
    assert (status, reply) == (400, {"error": "There is no such brain."})


def test_a_guest_may_not_change_or_test_a_setting(live):
    settings = FakeSettings()
    running = live(settings)
    assert running.json("/api/settings", {"voice": {"chosen": "off"}}, GUEST)[0] == 403
    assert running.json("/api/settings_test", {"what": "voice", "id": "kokoro"}, GUEST)[0] == 403
    assert settings.calls == []


def test_the_host_tests_a_brain_and_gets_its_answer_as_it_is(live):
    settings = FakeSettings()
    running = live(settings)
    status, reply = running.json("/api/settings_test", {"what": "brain", "id": "glm"}, HOST)
    assert (status, reply) == (200, {"ok": True, "seconds": 0.4})
    assert settings.calls == [("test", Player("host", ""), {"what": "brain", "id": "glm"})]


def test_with_no_settings_object_the_host_reads_only_that_he_hosts_and_changes_are_refused(live):
    running = live(None)
    assert running.json("/api/settings", headers=HOST) == (200, {"host": True})
    assert running.json("/api/settings", headers=GUEST) == (200, {"host": False})
    assert running.json("/api/settings", {"voice": {"chosen": "off"}}, HOST)[0] == 404
    assert running.json("/api/settings_test", {"what": "voice", "id": "off"}, HOST)[0] == 404


def test_a_key_sent_to_the_settings_is_not_logged(live, caplog):
    running = live(FakeSettings())
    with caplog.at_level(logging.DEBUG):
        running.json("/api/settings", {"brain": {"provider": {"id": "claude", "key": "test-key-1234"}}}, HOST)
    assert "test-key-1234" not in caplog.text


def test_the_server_tells_the_table_where_it_listens(live):
    running = live(None)
    port = running.server.server_address[1]
    assert running.table.listened == [Address("127.0.0.1", port, "", False)]


def test_the_menu_is_a_command_route(live):
    running = live(None)
    assert running.json("/api/menu", {}, HOST) == (200, {"ok": True, "v": 3})
    assert running.table.calls[-1] == ("command", Player("host", ""), "menu", {})


def test_a_table_without_listening_is_served_too(tmp_path):
    class Older(FakeTable):
        listening = None

    config = Config.from_env({"DM_PORT": "0"}, root=make_root(tmp_path))
    running = start(Older(), config)
    try:
        assert running.json("/api/state", headers=HOST)[0] == 200
    finally:
        running.server.shutdown()
        running.server.server_close()
