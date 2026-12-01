"""Seats: players take ready heroes in the lobby; the host plays a seat whose owner is away."""

from types import SimpleNamespace

import pytest

from game.state.model import Fight, Game, Seat
from game.table.clients import GRACE, Clients
from game.table.errors import Refused
from game.table.seats import claim, is_host, may_act, played_by, unclaim

CONTENT = SimpleNamespace(act=SimpleNamespace(ready_heroes=("roman", "nina", "dottie")))


def lobby(host: str = "host") -> Game:
    return Game(id="g-1", world="dappled-downs", act="runaway-bestiary", zone="thimblewick", host=host)


def test_a_claim_adds_a_seat_with_the_next_id_and_its_owner():
    game = lobby()
    first = claim(game, CONTENT, "host", "roman")
    second = claim(game, CONTENT, "dana", "nina", name="Dana")
    assert (first.id, first.hero, first.owner) == (1, "roman", "host")
    assert (second.id, second.hero, second.owner, second.owner_name) == (2, "nina", "dana", "Dana")
    assert game.seats == [first, second]


def test_the_next_id_follows_the_highest_even_after_an_unclaim():
    game = lobby()
    claim(game, CONTENT, "host", "roman")
    claim(game, CONTENT, "dana", "nina")
    unclaim(game, "host", 1)
    assert claim(game, CONTENT, "host", "dottie").id == 3


def test_a_hero_can_be_claimed_once():
    game = lobby()
    claim(game, CONTENT, "host", "roman")
    with pytest.raises(Refused) as caught:
        claim(game, CONTENT, "dana", "roman")
    assert caught.value.status == 409


def test_a_player_may_own_several_seats():
    game = lobby()
    claim(game, CONTENT, "host", "roman")
    claim(game, CONTENT, "host", "nina")
    assert [s.owner for s in game.seats] == ["host", "host"]


def test_only_ready_heroes_can_be_claimed():
    with pytest.raises(Refused) as caught:
        claim(lobby(), CONTENT, "host", "gandalf")
    assert caught.value.status == 400


def test_claims_happen_only_in_the_lobby():
    game = lobby()
    game.phase = "play"
    with pytest.raises(Refused) as caught:
        claim(game, CONTENT, "host", "roman")
    assert caught.value.status == 409


def test_nobody_cannot_claim():
    with pytest.raises(Refused) as caught:
        claim(lobby(), CONTENT, "", "roman")
    assert caught.value.status == 403


def test_an_owner_unclaims_their_seat():
    game = lobby()
    claim(game, CONTENT, "dana", "nina")
    unclaim(game, "dana", 1)
    assert game.seats == []


def test_a_guest_cannot_unclaim_another_seat_but_the_host_can():
    game = lobby()
    claim(game, CONTENT, "dana", "nina")
    with pytest.raises(Refused) as caught:
        unclaim(game, "zed", 1)
    assert caught.value.status == 403
    unclaim(game, "host", 1)
    assert game.seats == []


def test_unclaim_of_a_missing_seat_or_after_begin_is_refused():
    game = lobby()
    with pytest.raises(Refused) as missing:
        unclaim(game, "host", 9)
    assert missing.value.status == 400
    claim(game, CONTENT, "dana", "nina")
    game.phase = "play"
    with pytest.raises(Refused) as begun:
        unclaim(game, "dana", 1)
    assert begun.value.status == 409


def test_the_host_is_this_mac_or_the_games_host():
    game = lobby(host="gate:7")
    assert is_host(game, "host") and is_host(game, "gate:7")
    assert not is_host(game, "dana") and not is_host(game, "")
    game.host = None
    assert is_host(game, "host") and not is_host(game, "dana")


def away_clients() -> Clients:
    clients = Clients()
    clients.opened("dana")
    clients.closed("dana", now=1000.0)
    return clients


def test_a_seat_is_played_by_its_owner_while_online_else_the_host():
    game = lobby(host="host")
    seat = Seat(id=2, hero="nina", owner="dana")
    clients = away_clients()
    assert played_by(game, clients, seat, now=1000.0 + GRACE - 1) == "dana"
    assert played_by(game, clients, seat, now=1000.0 + GRACE + 1) == "host"


def test_a_seat_without_an_owner_is_played_by_the_host():
    game = lobby(host="gate:7")
    assert played_by(game, Clients(), Seat(id=1, hero="roman"), now=0.0) == "gate:7"
    game.host = None
    assert played_by(game, Clients(), Seat(id=1, hero="roman"), now=0.0) == "host"


def test_may_act_lets_the_owner_and_refuses_others():
    game = lobby()
    game.seats = [Seat(id=1, hero="roman", owner="host"), Seat(id=2, hero="nina", owner="dana")]
    clients = Clients()
    clients.opened("dana")
    assert may_act(game, clients, "dana", 2, now=0.0) is None
    for who, seat in (("dana", 1), ("host", 2), ("zed", 2)):
        with pytest.raises(Refused) as caught:
            may_act(game, clients, who, seat, now=0.0)
        assert (caught.value.status, caught.value.reason) == (403, "That is not your hero.")


def test_the_host_may_act_for_an_away_owner_and_the_owner_still_may():
    game = lobby()
    game.seats = [Seat(id=2, hero="nina", owner="dana")]
    clients = away_clients()
    later = 1000.0 + GRACE + 1
    assert may_act(game, clients, "host", 2, now=later) is None
    assert may_act(game, clients, "dana", 2, now=later) is None


def test_may_act_on_a_missing_seat_is_bad_input():
    with pytest.raises(Refused) as caught:
        may_act(lobby(), Clients(), "host", 5, now=0.0)
    assert caught.value.status == 400


def test_may_act_does_not_look_at_turns():
    game = lobby()
    game.seats = [Seat(id=1, hero="roman", owner="host")]
    game.fight = Fight(order=["gorp", "roman"])
    assert may_act(game, Clients(), "host", 1, now=0.0) is None
