"""Commands (docs/integration.md section 3): owner and floor checks, refusals with reasons, and the jobs they start."""

import pytest

from game.state.model import Fight
from game.table.errors import Refused
from game.table.identity import Player
from tests.table.real_world import real_game
from tests.table.tables import GUEST, HOST, Echo, Screens, close, make_table, reply, say

P2 = Player("p2", "")  # the owner of seat 2 in real_game()


@pytest.fixture
def table(tmp_path):
    made = make_table(tmp_path)
    yield made
    close(made)


def in_play(table, heroes=None):
    """The real Well Lane game on the table, both owners online."""
    table.game = real_game(heroes)
    table.subscribe(HOST)
    table.subscribe(P2)
    return table.game


def refusal(table, player, kind, **args) -> Refused:
    with pytest.raises(Refused) as refused:
        table.command(player, kind, args)
    return refused.value


def test_claim_takes_a_seat_and_the_lobby_shows_who_took_it(table):
    table.subscribe(GUEST)
    table.command(GUEST, "name", {"name": "Nina"})
    assert table.command(GUEST, "claim", {"hero": "nina"})["seat"] == 1
    nina = next(h for h in table.state(GUEST)["ready"] if h["id"] == "nina")
    assert nina["taken_by"] == "Nina"
    assert refusal(table, HOST, "claim", hero="nina").status == 409
    table.command(GUEST, "unclaim", {"seat": 1})
    assert table.game.seats == []


def test_only_the_host_begins_and_only_when_every_owner_is_online(table):
    table.subscribe(HOST)
    table.command(HOST, "claim", {"hero": "roman"})
    table.game.seats.append(type(table.game.seats[0])(2, "nina", "guest-1", "Nina"))
    assert refusal(table, GUEST, "begin").status == 403
    assert "Waiting for Nina" in refusal(table, HOST, "begin").reason
    table.subscribe(GUEST)
    table.command(HOST, "begin", {})
    assert table.game.phase == "play"
    assert table.idle(10)


def test_begin_needs_a_hero_first(table):
    table.subscribe(HOST)
    assert refusal(table, HOST, "begin").reason == "Take a hero first."


def test_a_seat_command_from_someone_else_is_403_and_a_closed_floor_is_409_with_its_why(table):
    in_play(table)
    assert refusal(table, GUEST, "say", seat=1, text="hi").status == 403
    table.floor.busy("dm")
    refused = refusal(table, HOST, "say", seat=1, text="hi")
    assert (refused.status, refused.reason) == (409, "The DM is thinking.")


def test_in_a_fight_a_say_from_the_wrong_seat_is_refused_with_whose_turn_it_is(table):
    game = in_play(table)
    game.fight = Fight(order=["roman", "nina", "nib"], move_left=7)
    refused = refusal(table, P2, "say", seat=2, text="I hit Nib")
    assert (refused.status, refused.reason) == (409, "It is Roman's turn.")


def test_a_say_shows_the_players_words_by_the_hero_and_the_dm_answers(tmp_path):
    brain = Echo(when={"wave": reply(say("nib", "What are YOU looking at?", "squeaky"))})
    table = make_table(tmp_path, brain=brain)
    try:
        game = in_play(table)
        q = table.subscribe(HOST)
        table.command(HOST, "say", {"seat": 1, "text": "I wave at Nib"})
        assert table.idle(10)
        lines = [b for b in _all(q) if b["kind"] == "line"]
        assert [(b["by"], b["text"]) for b in lines] == [
            ("roman", "I wave at Nib"),
            ("nib", "What are YOU looking at?"),
        ]
        assert lines[0]["audio"] is None and lines[1]["audio"]
        assert len(brain.calls) == 1
        assert game is not table.game
    finally:
        close(table)


def test_a_command_that_starts_a_job_never_shows_the_floor_open_in_its_own_beats(table):
    in_play(table)
    q = table.subscribe(HOST)
    table.command(HOST, "say", {"seat": 1, "text": "Hello, Nib"})
    assert table.idle(10)
    line = next(b for b in _all(q) if b["kind"] == "line" and b["by"] == "roman")
    assert line["state"]["floor"]["open"] is False


def test_a_free_walk_moves_the_hero_and_its_followers_and_starts_no_job(table):
    in_play(table, {"roman": "T22", "nina": "J23"})
    table.game.figures["nib"].cell = (40, 30)
    table.game.figures["gorp"].cell = (42, 30)
    folio = table.game.figures["folio"].cell
    table.command(HOST, "walk", {"seat": 1, "cell": [24, 22]})
    assert max(abs(a - b) for a, b in zip(table.game.figures["roman"].cell, (24, 22), strict=True)) <= 1
    assert table.game.figures["folio"].cell != folio
    assert not table.director.busy() and table.floor.view()["open"]


def test_a_walk_up_to_someone_who_never_spoke_has_them_speak_first(tmp_path):
    """The owner, 2026-11-23: "Nobody starts to talk with me" (game/table/greeting.py), on a click's walk too."""
    brain = Echo()
    table = make_table(tmp_path, brain)
    try:
        game = in_play(table, {"roman": "T22", "nina": "Z16"})  # both far from the pie thieves: no fight
        game.greeted = []
        table.command(HOST, "walk", {"seat": 1, "cell": [22, 16]})  # beside the mayor (V17)
        assert table.idle(20)
        asks = [user for _, user in brain.calls if "speaks to Roman first" in user]
        assert len(asks) == 1 and "Mayor" in asks[0]
        assert "mayor" in table.game.greeted
    finally:
        close(table)


def test_a_walk_into_sight_of_the_pie_thieves_starts_the_fight(tmp_path):
    table = make_table(tmp_path)
    try:
        in_play(table, {"roman": "K18", "nina": "H10"})
        table.command(HOST, "walk", {"seat": 1, "cell": [11, 19]})
        assert table.idle(20)
        fight = table.game.fight
        assert fight is not None and {"roman", "nina", "nib", "gorp"} <= set(fight.order)
    finally:
        close(table)


def test_end_turn_works_on_my_turn_before_i_do_anything(tmp_path):
    table = make_table(tmp_path)
    try:
        game = in_play(table)
        game.fight = Fight(order=["roman", "nina", "nib", "gorp"], move_left=7)
        table.command(HOST, "end_turn", {"seat": 1})
        assert table.idle(10)
        assert table.game.fight.current == "nina"
    finally:
        close(table)


def test_end_turn_is_refused_outside_a_fight_and_on_someone_elses_turn(table):
    game = in_play(table)
    assert "nobody has turns" in refusal(table, HOST, "end_turn", seat=1).reason
    game.fight = Fight(order=["nina", "roman", "nib"], move_left=7)
    assert refusal(table, HOST, "end_turn", seat=1).reason == "It is Nina's turn."


def test_end_turn_while_the_dm_answers_that_hero_is_pending_and_ends_the_turn_after(tmp_path):
    table = make_table(tmp_path)
    try:
        game = in_play(table)
        game.fight = Fight(order=["roman", "nina", "nib", "gorp"], move_left=7)
        table.director.add("after_turn")  # a job that keeps the director busy (nothing to do on a hero's turn)
        assert table.command(HOST, "end_turn", {"seat": 1}) == {"v": table.game.v, "pending": True}
        assert table.end_pending
        assert table.idle(10)
        assert table.game.fight.current == "nina" and not table.end_pending
    finally:
        close(table)


def test_pass_words_in_a_fight_end_the_turn_without_asking_the_dm(tmp_path):
    brain = Echo()
    table = make_table(tmp_path, brain=brain)
    try:
        game = in_play(table)
        game.fight = Fight(order=["roman", "nina", "nib", "gorp"], move_left=7)
        table.command(HOST, "say", {"seat": 1, "text": "I pass my turn"})
        assert table.idle(10)
        assert table.game.fight.current == "nina"
        assert brain.calls == []
    finally:
        close(table)


def test_travel_needs_a_hero_beside_the_exit_and_takes_the_whole_party(tmp_path):
    table = make_table(tmp_path)
    try:
        in_play(table, {"roman": "J24", "nina": "T22"})
        for fid in ("nib", "gorp"):
            table.game.figures[fid].zone = "underburrow"
            table.game.figures[fid].cell = (40, 40)
        assert "Walk to the way out" in refusal(table, P2, "travel", seat=2, exit=[1, 1]).reason
        table.command(P2, "travel", {"seat": 2, "exit": [9, 25]})
        assert table.idle(30)
        game = table.game
        assert game.zone == "underburrow"
        assert {"roman", "nina", "folio"} <= {f.id for f in game.here()}
    finally:
        close(table)


def test_travel_from_a_few_squares_off_walks_the_asking_hero_up_to_the_exit_first(tmp_path):
    """The old well's model covers the squares round its exit: a click on it from the lane still takes the party."""
    table = make_table(tmp_path)
    try:
        in_play(table, {"roman": "J20", "nina": "T22"})
        for fid in ("nib", "gorp"):
            table.game.figures[fid].zone = "underburrow"
            table.game.figures[fid].cell = (40, 40)
        table.command(P2, "travel", {"seat": 2, "exit": [9, 25]})
        assert table.idle(30)
        assert table.game.zone == "underburrow"
        assert {"roman", "nina", "folio"} <= {f.id for f in table.game.here()}
    finally:
        close(table)


def test_a_square_that_is_no_exit_is_still_refused_from_afar(tmp_path):
    table = make_table(tmp_path)
    try:
        in_play(table, {"roman": "J20", "nina": "T22"})
        assert "Walk to the way out" in refusal(table, P2, "travel", seat=2, exit=[3, 3]).reason
        assert table.game.figures["nina"].cell == (19, 21)
    finally:
        close(table)


def test_heard_from_every_online_owner_opens_the_floor(tmp_path):
    table = make_table(tmp_path)
    try:
        in_play(table)
        table.floor.reply_done(50, 1000, {"host": "Roman", "p2": "Nina"}, table.clock())
        table.command(HOST, "heard", {"seq": 50})
        assert not table.floor.view()["open"] and table.floor.view()["why"] == "Not yet: Nina is still listening."
        table.command(P2, "heard", {"seq": 50})
        assert table.floor.view()["open"]
    finally:
        close(table)


def test_new_goes_back_to_a_fresh_lobby_for_the_host_only(table):
    in_play(table)
    assert refusal(table, P2, "new", campaign="runaway-bestiary", mode="solo").status == 403
    table.command(HOST, "new", {"campaign": "runaway-bestiary", "mode": "multiplayer"})
    assert table.game.phase == "lobby" and table.game.seats == []
    assert table.game.host == "host"


def test_a_new_game_is_newer_than_the_old_one_for_every_open_screen(table):
    # a screen keeps the state with the highest v (web/js/play/states.js): a fresh game that began again at 0
    # was dropped by every open screen, so New game did nothing until a reload
    in_play(table)
    before = table.game.v
    assert before > 0
    table.command(HOST, "new", {"campaign": "runaway-bestiary", "mode": "multiplayer"})
    assert table.game.v > before


def _all(q) -> list[dict]:
    out = []
    while not q.empty():
        beat = q.get_nowait()
        if beat is not None:
            out.append(beat)
    return out


def test_screens_helper_drives_two_players_through_the_lobby(tmp_path):
    table = make_table(tmp_path)
    try:
        screens = Screens(table)
        screens.lobby()
        assert table.game.phase == "play"
        assert {"roman", "nina"} <= set(table.game.figures)
    finally:
        close(table)


def test_travel_in_a_fight_is_refused_with_the_fight_as_the_reason(tmp_path):
    """play-1 finding 13: in a fight, with Roman beside the well, the refusal read "Walk to the way out first"."""
    table = make_table(tmp_path)
    try:
        in_play(table, {"roman": "J24", "nina": "K24"})
        table.game.fight = Fight(order=["roman", "nib", "nina", "gorp"], move_left=6)
        reason = refusal(table, HOST, "travel", seat=1, exit=[9, 25]).reason
        assert reason == "Not while a fight is on: the party goes on together once it is over."
    finally:
        close(table)
