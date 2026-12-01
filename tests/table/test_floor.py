"""The floor: who may act now (SPEC section 5). Closed while the DM thinks, a cutscene plays or a creature takes
its turn; after a reply it stays closed until every online owner's screen has played the last beat, or 30 s past
the reply's voiced length."""

from game.state.model import Fight, Figure, Game, Seat
from game.table.floor import DM_THINKING, Floor

OWNERS = {"host": "Roman", "dana": "Nina"}


def test_a_new_floor_is_open():
    assert Floor().view() == {"open": True, "why": None, "busy": None}


def test_busy_closes_it_with_the_reason():
    floor = Floor()
    floor.busy("dm")
    assert floor.view() == {"open": False, "why": DM_THINKING, "busy": "dm"}
    assert DM_THINKING == "The DM is thinking."


def test_busy_takes_its_own_why():
    floor = Floor()
    floor.busy("turn", "Gorp is taking a turn.")
    assert floor.view() == {"open": False, "why": "Gorp is taking a turn.", "busy": "turn"}
    floor.busy("cutscene")
    assert floor.view()["busy"] == "cutscene" and floor.view()["why"]


def test_both_screens_heard_opens_it():
    floor = Floor()
    floor.busy("dm")
    floor.reply_done(last_seq=20, voiced_ms=4000, owners_online=OWNERS, now=100.0)
    assert floor.view() == {
        "open": False,
        "why": "Not yet: Roman and Nina are still listening.",
        "busy": "screens",
        "waiting": ["host", "dana"],  # a screen still playing says so itself (play-1: Nina read her own name)
    }
    assert floor.heard("host", 20, now=101.0) is False
    assert floor.view()["why"] == "Not yet: Nina is still listening."
    assert floor.view()["waiting"] == ["dana"]
    assert floor.heard("dana", 20, now=102.0) is True
    assert floor.view()["open"]


def test_an_older_seq_is_not_the_last_beat():
    floor = Floor()
    floor.reply_done(last_seq=20, voiced_ms=0, owners_online={"dana": "Nina"}, now=100.0)
    assert floor.heard("dana", 19, now=101.0) is False
    assert not floor.view()["open"]


def test_one_silent_screen_opens_it_at_the_deadline():
    floor = Floor()
    floor.reply_done(last_seq=20, voiced_ms=4000, owners_online=OWNERS, now=100.0)
    floor.heard("host", 20, now=101.0)
    assert floor.tick(now=133.9) is False
    assert not floor.view()["open"]
    assert floor.tick(now=134.0) is True
    assert floor.view()["open"]
    assert floor.tick(now=135.0) is False  # it opened once


def test_a_reply_with_no_online_owner_opens_at_once():
    floor = Floor()
    floor.busy("dm")
    floor.reply_done(last_seq=5, voiced_ms=1000, owners_online={}, now=10.0)
    assert floor.view()["open"]


def test_a_screen_that_heard_before_the_reply_was_done_counts():
    floor = Floor()
    floor.heard("host", 20, now=99.0)
    floor.reply_done(last_seq=20, voiced_ms=0, owners_online={"host": "Roman"}, now=100.0)
    assert floor.view()["open"]


def test_a_new_busy_while_waiting_closes_it_again_and_drops_the_wait():
    floor = Floor()
    floor.reply_done(last_seq=20, voiced_ms=0, owners_online=OWNERS, now=100.0)
    floor.busy("dm")
    assert floor.view()["busy"] == "dm"
    assert floor.heard("host", 20, now=101.0) is False
    assert floor.heard("dana", 20, now=101.0) is False
    assert floor.tick(now=1000.0) is False
    assert floor.view() == {"open": False, "why": DM_THINKING, "busy": "dm"}


def test_open_opens_it():
    floor = Floor()
    floor.busy("cutscene")
    floor.open()
    assert floor.view()["open"]


def fight_game() -> Game:
    game = Game(id="g", world="w", act="a", zone="z", phase="play")
    for fid, name, side in (("roman", "Roman", "hero"), ("nina", "Nina", "hero"), ("gorp", "Gorp", "foe")):
        game.figures[fid] = Figure(fid, name, "person", "m", "z", (0, 0), side, 5, 5, 10, 6)
    game.seats = [Seat(1, "roman", "host"), Seat(2, "nina", "dana")]
    return game


def test_refusal_outside_a_fight_is_none_when_open():
    assert Floor().refusal(fight_game(), 1) is None


def test_refusal_when_closed_is_its_why():
    floor = Floor()
    floor.busy("dm")
    assert floor.refusal(fight_game(), 1) == DM_THINKING


def test_refusal_in_a_fight_names_whose_turn_it_is():
    game = fight_game()
    game.fight = Fight(order=["roman", "gorp", "nina"], at=1)
    assert Floor().refusal(game, 1) == "It is Gorp's turn."
    game.fight.at = 0
    assert Floor().refusal(game, 1) is None
    assert Floor().refusal(game, 2) == "It is Roman's turn."


def test_screens_that_heard_an_older_game_do_not_open_a_new_reply():
    floor = Floor()
    floor.heard("host", 214, 0.0)
    floor.busy("dm")
    floor.reply_done(230, 0, {"host": "Roman"}, 1.0)  # seq keeps rising across games (game/table/beats.py)
    assert floor.view()["open"] is False


def test_a_held_floor_does_not_reach_its_deadline_and_release_pushes_it():
    floor = Floor()
    floor.reply_done(last_seq=20, voiced_ms=4000, owners_online=OWNERS, now=100.0)  # deadline 134
    floor.hold(110.0)
    assert floor.tick(now=500.0) is False
    assert floor.view()["busy"] == "screens"
    floor.release(150.0)  # held 40 s: the deadline is now 174
    assert floor.tick(now=173.9) is False
    assert floor.tick(now=174.0) is True


def test_a_held_floor_still_opens_when_every_screen_heard():
    floor = Floor()
    floor.reply_done(last_seq=20, voiced_ms=0, owners_online=OWNERS, now=100.0)
    floor.hold(101.0)
    floor.heard("host", 20, now=102.0)
    assert floor.heard("dana", 20, now=103.0) is True


def test_holding_twice_counts_from_the_first_and_a_release_without_a_hold_does_nothing():
    floor = Floor()
    floor.release(50.0)
    floor.reply_done(last_seq=20, voiced_ms=0, owners_online=OWNERS, now=100.0)  # deadline 130
    floor.hold(110.0)
    floor.hold(120.0)
    floor.release(130.0)  # held 20 s: 150
    assert floor.tick(now=149.0) is False
    assert floor.tick(now=150.0) is True


def test_a_wait_that_starts_while_held_counts_from_the_release():
    floor = Floor()
    floor.hold(100.0)
    floor.reply_done(last_seq=20, voiced_ms=0, owners_online=OWNERS, now=100.0)  # deadline 130
    floor.release(160.0)  # 190
    assert floor.tick(now=189.0) is False
    assert floor.tick(now=190.0) is True
