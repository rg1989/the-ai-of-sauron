"""The menu, starting a game and its mode (docs/SPEC.md section 5b), on the real table and content.

- A fresh server is in the menu: no figures, no seats, no mode, the campaigns with their covers.
- new {campaign, mode}: host only; an unknown campaign or mode is refused; a lobby of that campaign in that mode,
  at the table's difficulty, from the menu, a lobby or a game in play.
- Solo: a guest's claim is refused with a plain reason; the host takes several heroes. Multiplayer: both take one.
- menu {}: host only; from a lobby back to the menu; refused in play.
- The snapshot: mode, campaign, campaigns, and the invite of a multiplayer lobby.
"""

import pytest

from game.table.errors import Refused
from game.table.invite import Address
from tests.table.tables import GUEST, HOST, close, make_table

STORY = "runaway-bestiary"


@pytest.fixture
def table(tmp_path):
    made = make_table(tmp_path, mode=None)
    made.subscribe(HOST)
    made.subscribe(GUEST)
    yield made
    close(made)


def refusal(table, player, kind: str, **args) -> Refused:
    with pytest.raises(Refused) as caught:
        table.command(player, kind, args)
    return caught.value


def new(table, mode: str = "multiplayer", player=HOST) -> dict:
    return table.command(player, "new", {"campaign": STORY, "mode": mode})


def test_a_fresh_server_is_in_the_menu_with_no_figures_and_lists_the_campaigns(table):
    state = table.state(HOST)
    assert state["phase"] == "menu" and state["figures"] == [] and state["seats"] == []
    assert state["mode"] is None and state["campaign"] is None and state["invite"] is None
    assert "ready" not in state
    assert [c["id"] for c in state["campaigns"]] == [STORY]
    assert state["campaigns"][0]["cover"].startswith("/art/")


def test_a_fresh_server_starts_at_the_level_of_a_new_game(table):
    assert table.state(HOST)["difficulty"]["level"] == "story"


def test_new_is_the_hosts_only(table):
    assert refusal(table, GUEST, "new", campaign=STORY, mode="multiplayer").status == 403
    assert table.game.phase == "menu"


def test_new_refuses_an_unknown_campaign_or_mode_and_a_missing_one(table):
    assert refusal(table, HOST, "new", campaign="lost-mines", mode="solo").status == 400
    assert refusal(table, HOST, "new", campaign=STORY, mode="duet").status == 400
    assert refusal(table, HOST, "new").status == 400
    assert table.game.phase == "menu"


def test_new_makes_a_lobby_of_that_campaign_in_that_mode(table):
    v = table.game.v
    new(table, "solo")
    state = table.state(HOST)
    assert state["phase"] == "lobby" and state["mode"] == "solo"
    assert state["campaign"] == {"id": STORY, "name": "The Runaway Bestiary"}
    assert state["v"] > v and state["ready"] and state["figures"]


def test_new_keeps_the_tables_difficulty(table):
    table.command(HOST, "difficulty", {"level": "hard"})
    new(table)
    assert table.game.difficulty == "hard"


def test_in_solo_a_guests_claim_is_refused_and_the_host_takes_several_heroes(table):
    new(table, "solo")
    refused = refusal(table, GUEST, "claim", hero="nina")
    assert refused.status == 403 and "solo" in refused.reason
    table.command(HOST, "claim", {"hero": "roman"})
    table.command(HOST, "claim", {"hero": "nina"})
    assert [(s.hero, s.owner) for s in table.game.seats] == [("roman", "host"), ("nina", "host")]


def test_in_multiplayer_both_take_a_hero(table):
    new(table, "multiplayer")
    table.command(HOST, "claim", {"hero": "roman"})
    table.command(GUEST, "claim", {"hero": "nina"})
    assert [s.owner for s in table.game.seats] == ["host", "guest-1"]


def test_in_the_menu_nobody_takes_a_hero_or_begins(table):
    assert "No story" in refusal(table, HOST, "claim", hero="roman").reason
    assert "No story" in refusal(table, HOST, "begin").reason


def test_menu_takes_a_lobby_back_to_the_menu_keeping_the_level(table):
    new(table)
    table.command(HOST, "difficulty", {"level": "easy"})
    table.command(HOST, "claim", {"hero": "roman"})
    v = table.game.v
    table.command(HOST, "menu", {})
    state = table.state(HOST)
    assert state["phase"] == "menu" and state["figures"] == [] and state["seats"] == []
    assert state["difficulty"]["level"] == "easy" and state["v"] > v and table.game.host == "host"


def test_menu_is_the_hosts_only(table):
    new(table)
    assert refusal(table, GUEST, "menu").status == 403
    assert table.game.phase == "lobby"


def test_menu_is_refused_in_play(table):
    new(table)
    table.command(HOST, "claim", {"hero": "roman"})
    table.command(HOST, "begin", {})
    assert table.idle(10)
    assert refusal(table, HOST, "menu").status == 409
    assert table.game.phase == "play"


def test_new_from_a_game_in_play_makes_a_fresh_lobby(table):
    new(table, "solo")
    table.command(HOST, "claim", {"hero": "roman"})
    table.command(HOST, "begin", {})
    assert table.idle(10)
    new(table, "multiplayer")
    assert table.game.phase == "lobby" and table.game.mode == "multiplayer" and table.game.seats == []


def test_begin_still_needs_a_hero_and_every_owner_online(table):
    new(table)
    assert refusal(table, HOST, "begin").reason == "Take a hero first."
    table.command(GUEST, "claim", {"hero": "nina"})
    table.clients.closed(GUEST.id, table.clock())  # her only screen closes
    table.clock.advance(60)
    assert refusal(table, HOST, "begin").reason.startswith("Waiting for")


def test_a_multiplayer_lobby_carries_the_invite_and_a_solo_one_does_not(table):
    new(table, "solo")
    assert table.state(HOST)["invite"] is None
    new(table, "multiplayer")
    assert table.state(HOST)["invite"] == {"url": None, "lan": None, "here": "http://guest.localhost:8800"}


def test_the_invite_says_where_the_server_listens(table):
    table.listening(Address("127.0.0.1", 8811, public_url="https://dnd.example.cc"))
    new(table, "multiplayer")
    shown = table.state(HOST)["invite"]
    assert shown == {"url": "https://dnd.example.cc", "lan": None, "here": "http://guest.localhost:8811"}


def test_the_invite_offers_the_wifi_address_when_the_server_listens_beyond_this_mac(table):
    table.listening(Address("0.0.0.0", 8800), find_ip=lambda: "192.168.1.23")
    new(table, "multiplayer")
    assert table.state(HOST)["invite"]["lan"] == "http://192.168.1.23:8800"


def test_the_campaigns_are_listed_in_the_lobby_and_in_play_too(table):
    new(table, "solo")
    assert [c["id"] for c in table.state(HOST)["campaigns"]] == [STORY]
    table.command(HOST, "claim", {"hero": "roman"})
    table.command(HOST, "begin", {})
    assert table.idle(10)
    assert [c["id"] for c in table.state(HOST)["campaigns"]] == [STORY]  # New Adventure from the title in play
