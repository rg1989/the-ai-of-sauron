"""The whole table pauses while a player has the game menu open (docs/SPEC.md 5b, Pause; docs/contracts.md
`paused` and POST /api/pause): every other command is refused with the reason, the floor's wait for screens does
not count paused time, and the snapshot names who paused."""

import pytest

from game.table.clients import GRACE
from game.table.errors import Refused
from tests.table.tables import GUEST, HOST, STORY, Clock, Screens, close, make_table


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def table(tmp_path, clock):
    made = make_table(tmp_path, clock=clock)
    yield made
    close(made)


@pytest.fixture
def screens(table):
    shown = Screens(table)
    shown.lobby()
    return shown


def paused(table):
    return table.state(GUEST)["paused"]


def refusal(table, player, command, **args) -> Refused:
    with pytest.raises(Refused) as refused:
        table.command(player, command, args)
    return refused.value


def test_one_player_pauses_and_every_screen_sees_who(screens):
    table = screens.table
    assert paused(table) is None
    before = screens.last_seq()
    screens.do("host", "pause", on=True)
    assert paused(table) == {"by": ["Roman"]}
    assert table.state(HOST)["paused"] == {"by": ["Roman"]}
    states = [b for b in screens.since(before, "guest") if b["kind"] == "state"]
    assert states and states[0]["state"]["paused"] == {"by": ["Roman"]}
    screens.do("host", "pause", on=False)
    assert paused(table) is None


def test_two_players_pause_and_it_goes_on_when_the_last_closes(screens):
    table = screens.table
    screens.do("host", "pause", on=True)
    screens.do("guest", "pause", on=True)
    assert paused(table) == {"by": ["Roman", "Nina"]}
    screens.do("host", "pause", on=False)
    assert paused(table) == {"by": ["Nina"]}
    screens.do("guest", "pause", on=False)
    assert paused(table) is None


def test_pausing_twice_changes_nothing(screens):
    screens.do("host", "pause", on=True)
    before = screens.last_seq()
    screens.do("host", "pause", on=True)
    assert screens.last_seq() == before
    assert paused(screens.table) == {"by": ["Roman"]}


def test_the_host_resumes_for_everyone(screens):
    table = screens.table
    screens.do("guest", "pause", on=True)
    assert refusal(table, GUEST, "pause", on=False, all=True).status == 403
    screens.do("host", "pause", on=False, all=True)
    assert paused(table) is None


def test_a_pausing_player_whose_screen_goes_away_resumes(screens, clock):
    table = screens.table
    screens.do("guest", "pause", on=True)
    table.unsubscribe(GUEST, screens.queues["guest"])
    table.tick()
    assert paused(table) == {"by": ["Nina"]}  # a reload is not leaving: online for GRACE seconds
    clock.advance(GRACE + 1)
    table.tick()
    assert paused(table) is None


def test_every_other_command_is_refused_with_who_paused(screens):
    table = screens.table
    screens.do("host", "pause", on=True)
    said = refusal(table, GUEST, "say", seat=2, text="I look around.")
    assert (said.status, said.reason) == (409, "Roman paused the game.")
    assert refusal(table, HOST, "end_turn", seat=1).reason == "Roman paused the game."
    assert refusal(table, GUEST, "rest", kind="short").reason == "Roman paused the game."
    screens.do("guest", "pause", on=True)
    assert refusal(table, GUEST, "walk", seat=2, cell=[3, 3]).reason == "Roman and Nina paused the game."


def test_heard_name_and_the_difficulty_still_work_while_paused(screens):
    table = screens.table
    screens.do("host", "pause", on=True)
    table.command(GUEST, "heard", {"seq": screens.last_seq()})
    table.command(GUEST, "name", {"name": "Nina B"})
    table.command(HOST, "difficulty", {"level": "easy"})
    assert table.game.difficulty == "easy"
    assert paused(table) == {"by": ["Roman"]}


def test_the_host_may_start_a_new_game_and_that_ends_the_pause(screens):
    table = screens.table
    screens.do("guest", "pause", on=True)
    screens.do("host", "new", campaign=STORY, mode="multiplayer")
    assert table.game.phase == "lobby"
    assert paused(table) is None


def test_a_lobby_is_never_paused(table):
    screens = Screens(table)
    screens.do("host", "name", name="Roman")
    before = screens.last_seq()
    assert table.command(HOST, "pause", {"on": True})["paused"] is None
    assert paused(table) is None
    assert screens.last_seq() == before
    table.command(HOST, "claim", {"hero": "roman"})  # nothing is refused in a lobby


def test_pause_needs_on_true_or_false(screens):
    assert refusal(screens.table, HOST, "pause").status == 400
    assert refusal(screens.table, HOST, "pause", on="yes").status == 400


def test_the_snapshot_names_players_never_their_ids(screens):
    screens.do("guest", "pause", on=True)
    shown = paused(screens.table)
    assert shown == {"by": ["Nina"]}
    assert GUEST.id not in str(shown)


def test_a_restart_is_never_paused(tmp_path, screens):
    screens.do("host", "pause", on=True)
    screens.table.save()
    again = make_table(tmp_path)
    try:
        assert again.game.phase == "play"
        assert again.state(HOST)["paused"] is None
    finally:
        close(again)


def test_the_floor_wait_for_screens_does_not_run_out_while_paused(screens, clock):
    table = screens.table
    table.command(HOST, "say", {"seat": 1, "text": "Hello there."})
    assert table.idle(30)
    assert table.floor.view()["busy"] == "screens"  # nobody reported the reply heard
    table.command(HOST, "pause", {"on": True})
    clock.advance(600)
    table.tick()
    assert table.floor.view()["busy"] == "screens"
    table.command(HOST, "pause", {"on": False})
    table.tick()
    assert table.floor.view()["busy"] == "screens"  # the deadline was pushed by the paused time
    clock.advance(600)
    table.tick()
    assert table.floor.view()["open"]
