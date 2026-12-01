"""The players connected to the table: open streams, a 10 s grace after the last one closes, names."""

from game.table.clients import GRACE, Clients


def test_a_player_with_an_open_stream_is_online():
    clients = Clients()
    clients.opened("dana", "Dana")
    assert clients.online("dana", now=1000.0)


def test_nobody_seen_is_offline():
    assert not Clients().online("dana", now=1000.0)


def test_a_reload_within_the_grace_keeps_the_player_online():
    clients = Clients()
    clients.opened("dana")
    clients.closed("dana", now=1000.0)
    assert GRACE == 10
    assert clients.online("dana", now=1000.0 + GRACE - 0.5)
    assert not clients.online("dana", now=1000.0 + GRACE + 0.5)


def test_two_screens_of_one_player_count_apart():
    clients = Clients()
    clients.opened("dana")
    clients.opened("dana")
    clients.closed("dana", now=1000.0)
    assert clients.online("dana", now=2000.0)
    clients.closed("dana", now=2000.0)
    assert not clients.online("dana", now=2020.0)


def test_closing_more_than_opened_never_goes_below_zero():
    clients = Clients()
    clients.closed("dana", now=0.0)
    clients.opened("dana")
    assert clients.online("dana", now=500.0)


def test_names_are_kept_and_cut_to_24():
    clients = Clients()
    clients.opened("dana", "Dana")
    assert clients.name("dana") == "Dana"
    clients.opened("dana")  # no name: the old one stays
    assert clients.name("dana") == "Dana"
    clients.set_name("dana", "D" * 30)
    assert clients.name("dana") == "D" * 24
    assert clients.name("nobody") == ""


def test_the_empty_id_is_never_recorded():
    clients = Clients()
    clients.opened("", "Ghost")
    clients.set_name("", "Ghost")
    assert not clients.online("", now=0.0)
    assert clients.ids() == []


def test_ids_lists_every_player_seen():
    clients = Clients()
    clients.opened("dana")
    clients.set_name("host", "Roman")
    assert sorted(clients.ids()) == ["dana", "host"]


def test_a_close_without_an_open_does_not_make_a_player_online():
    clients = Clients()
    clients.closed("x", now=100.0)
    assert not clients.online("x", now=105.0)
