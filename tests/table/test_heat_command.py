"""The heat level of a mature act (docs/notes/mature.md, point 2): POST /api/heat {level}, the host's only, in the
lobby and in play (also while paused); veiled is the default and a new game starts there again; a change is one
state beat {"what": "heat", "level"}; a job running meanwhile keeps the host's level. An act with no rating has no
level to set."""

import pytest

from game.table import pausing
from game.table.errors import Refused
from game.table.identity import Player
from game.table.table import Table
from game.voice.engines import SilentEngine
from game.voice.speaker import Speaker
from tests.table.mature_act import mature_content
from tests.table.real_world import real_content
from tests.table.tables import HOST, Clock, Echo, close

GUEST = Player("guest-1", "")
STORY = "runaway-bestiary"


@pytest.fixture
def table(tmp_path):
    made = []

    def make(content=None):
        content = content or mature_content()
        saves = tmp_path / f"saves{len(made)}"
        speaker = Speaker(SilentEngine(), content.voices, saves)
        built = Table(content, Echo(), speaker, saves, clock=Clock(), game_ids=lambda: "g-test", ticker=False)
        built.subscribe(HOST)
        built.subscribe(GUEST)
        built.command(HOST, "new", {"campaign": STORY, "mode": "multiplayer"})
        made.append(built)
        return built

    yield make
    for built in made:
        close(built)


def refused(table, player, **args) -> Refused:
    with pytest.raises(Refused) as caught:
        table.command(player, "heat", args)
    return caught.value


def test_a_mature_game_starts_veiled(table):
    game = table()
    assert game.state(HOST)["mature"]["heat"] == "veiled"


def test_only_the_host_sets_the_level(table):
    game = table()
    why = refused(game, GUEST, level="explicit")
    assert why.status == 403 and why.reason == "Only the host can do that."
    assert game.game.heat == "veiled"


def test_a_guest_sending_the_host_s_id_is_nobody(table):
    game = table()
    assert refused(game, Player("", ""), level="explicit").status == 403


def test_the_host_sets_it_with_one_state_beat(table):
    game = table()
    queue = game.subscribe(GUEST)
    game.command(HOST, "heat", {"level": "explicit"})
    beats = []
    while not queue.empty():
        beats.append(queue.get_nowait())
    heat = [b for b in beats if b and b.get("kind") == "state" and b.get("what") == "heat"]
    assert len(heat) == 1 and heat[0]["level"] == "explicit"
    assert heat[0]["state"]["mature"]["heat"] == "explicit"
    before = game.game.v
    game.command(HOST, "heat", {"level": "explicit"})
    assert game.game.v == before  # the same level: no second note on every screen


def test_an_unknown_level_is_refused(table):
    game = table()
    why = refused(game, HOST, level="steamy")
    assert why.status == 400 and why.reason == "There is no such level: Veiled or Explicit."


def test_a_plain_act_has_no_level(table):
    plain = table(real_content())
    assert refused(plain, HOST, level="explicit").reason == "This story has no intimate scenes to set."


def test_it_works_while_paused():
    assert "heat" in pausing.ALLOWED


def test_a_new_game_starts_veiled_again(table):
    game = table()
    game.command(HOST, "heat", {"level": "explicit"})
    game.command(HOST, "new", {"campaign": STORY, "mode": "multiplayer"})
    assert game.game.heat == "veiled"


def test_a_job_s_older_copy_keeps_the_host_s_level(table):
    game = table()
    copy = game.game.__class__(**{**game.game.__dict__})
    game.command(HOST, "heat", {"level": "explicit"})
    game.publish([], copy)
    assert game.game.heat == "explicit"
