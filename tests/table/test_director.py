"""The director (docs/integration.md section 4): jobs on a copy, the floor, creature turns, the end of a fight."""

import pytest

from game.dm.brain import BrainError
from game.state.model import Fight
from game.table.identity import Player
from tests.table.real_world import real_game
from tests.table.tables import HOST, Echo, close, do, make_table, reply, say

P2 = Player("p2", "")


@pytest.fixture
def made(tmp_path):
    tables = []

    def make(**kw):
        table = make_table(tmp_path, **kw)
        tables.append(table)
        return table

    yield make
    for table in tables:
        close(table)


def in_play(table, heroes=None, online=(HOST, P2)):
    table.game = real_game(heroes)
    queues = [table.subscribe(p) for p in online]
    return queues[0] if queues else None


def beats_of(q) -> list[dict]:
    out = []
    while not q.empty():
        beat = q.get_nowait()
        if beat is not None:
            out.append(beat)
    return out


def lines(beats) -> list[tuple[str, str]]:
    return [(b["by"], b["text"]) for b in beats if b["kind"] == "line"]


def test_a_job_closes_the_floor_and_after_it_waits_for_every_screen(made):
    table = made()
    q = in_play(table)
    table.command(HOST, "say", {"seat": 1, "text": "Hello there"})
    assert table.idle(10)
    beats = beats_of(q)
    busy = [b["state"]["floor"]["busy"] for b in beats if "state" in b]
    assert "dm" in busy
    assert table.floor.view() == {
        "open": False,
        "why": "Not yet: Roman and Nina are still listening.",
        "busy": "screens",
        "waiting": ["host", "p2"],
    }
    table.command(HOST, "heard", {"seq": table.beats.last_seq()})
    table.command(P2, "heard", {"seq": table.beats.last_seq()})
    assert table.floor.view()["open"]


def test_with_nobody_online_the_floor_opens_when_the_job_ends(made):
    table = made()
    in_play(table, online=())
    table.subscribe(HOST)
    table.unsubscribe(HOST, table.beats.subscribe("x"))
    table.command(HOST, "say", {"seat": 1, "text": "Hello"})
    assert table.idle(10)
    table.clock.advance(60)
    table.tick()
    assert table.floor.view()["open"]


def test_a_brain_failure_is_one_toast_and_nothing_else_changes(made):
    table = made(brain=Echo(BrainError("down"), BrainError("down")))
    q = in_play(table)
    before = {f.id: f.cell for f in table.game.figures.values()}
    table.command(HOST, "say", {"seat": 1, "text": "Hello"})
    assert table.idle(10)
    beats = beats_of(q)
    assert [b["text"] for b in beats if b["kind"] == "toast"] == ["The DM lost the thread. Say that again."]
    assert lines(beats) == [("roman", "Hello")]
    assert {f.id: f.cell for f in table.game.figures.values()} == before


def test_the_creatures_take_their_turns_by_code_and_one_brain_call_tells_them(made):
    brain = Echo()
    table = made(brain=brain)
    q = in_play(table)
    table.game.fight = Fight(order=["roman", "nib", "gorp", "nina"], move_left=7)
    table.command(HOST, "end_turn", {"seat": 1})
    assert table.idle(10)
    assert table.game.fight.current == "nina"
    beats = beats_of(q)
    turns = [b["who"] for b in beats if b.get("cue") == "turn"]
    assert turns == ["nib", "gorp", "nina"]
    assert [b["who"] for b in beats if b["kind"] == "roll"] == ["nib", "gorp"]
    assert len(brain.calls) == 1
    assert "These creature turns just happened" in brain.calls[0][1]


def test_when_the_brain_fails_code_tells_the_creature_turns_in_plain_lines(made):
    table = made(brain=Echo(BrainError("down"), BrainError("down")))
    q = in_play(table)
    table.game.fight = Fight(order=["roman", "nib", "nina", "gorp"], move_left=7)
    table.command(HOST, "end_turn", {"seat": 1})
    assert table.idle(10)
    told = lines(beats_of(q))
    assert told and all(by == "narrator" for by, _ in told)
    assert told[0][1].startswith("Nib ")


def test_a_say_that_does_nothing_on_my_turn_leaves_the_turn_mine(made):
    table = made()
    in_play(table)
    table.game.fight = Fight(order=["roman", "nina", "nib", "gorp"], move_left=7)
    table.command(HOST, "say", {"seat": 1, "text": "I look at the well"})
    assert table.idle(10)
    assert table.game.fight.current == "roman" and not table.game.fight.action_used


def test_a_reply_that_uses_the_action_with_no_movement_left_ends_the_turn(made):
    brain = Echo(when={"taunt": reply(say("narrator", "Nib turns pink with rage."), uses_action=True)})
    table = made(brain=brain)
    in_play(table)
    table.game.fight = Fight(order=["roman", "nina", "nib", "gorp"], move_left=0)
    table.command(HOST, "say", {"seat": 1, "text": "I taunt Nib"})
    assert table.idle(10)
    assert table.game.fight.current == "nina"


def test_the_dm_end_turn_act_ends_the_turn(made):
    brain = Echo(when={"enough": reply(say("narrator", "Roman steps back."), do("end_turn"))})
    table = made(brain=brain)
    in_play(table)
    table.game.fight = Fight(order=["roman", "nina", "nib", "gorp"], move_left=7)
    table.command(HOST, "say", {"seat": 1, "text": "That is enough for me"})
    assert table.idle(10)
    assert table.game.fight.current == "nina"


def test_end_turn_pressed_during_the_answer_ends_the_turn_when_it_settles(made):
    import threading

    gate = threading.Event()

    class Slow(Echo):
        def reply(self, system, user):
            gate.wait(5)
            return super().reply(system, user)

    table = made(brain=Slow())
    in_play(table)
    table.game.fight = Fight(order=["roman", "nina", "nib", "gorp"], move_left=7)
    table.command(HOST, "say", {"seat": 1, "text": "Hmm"})
    assert table.command(HOST, "end_turn", {"seat": 1})["pending"] is True
    gate.set()
    assert table.idle(10)
    assert table.game.fight.current == "nina" and not table.end_pending


def test_the_fight_ends_when_no_foe_stands_and_the_dm_tells_the_aftermath(made):
    brain = Echo()
    table = made(brain=brain)
    q = in_play(table)
    game = table.game
    game.figures["gorp"].status = "caught"
    game.figures["nib"].hp = 1
    game.fight = Fight(order=["roman", "nib", "nina"], move_left=7)
    for _ in range(20):
        table.command(HOST, "attack", {"seat": 1, "target": "nib"})
        assert table.idle(10)
        table.floor.open()
        if table.game.fight is None:
            break
        table.game.fight.at, table.game.fight.action_used, table.game.fight.move_left = 0, False, 7
    assert table.game.fight is None
    beats = beats_of(q)
    assert [b["what"] for b in beats if b["kind"] == "state" and b.get("what") == "fight_over"] == ["fight_over"]
    assert any("The fight is over." in user for _, user in brain.calls)
    after = [b for b in beats if b["seq"] > next(b["seq"] for b in beats if b.get("what") == "fight_over")]
    assert all(b["state"]["fight"] is None for b in after if "state" in b)


def test_a_new_game_drops_the_job_of_the_old_one(made):
    import threading

    gate = threading.Event()

    class Slow(Echo):
        def reply(self, system, user):
            gate.wait(5)
            return super().reply(system, user)

    table = made(brain=Slow())
    in_play(table)
    table.command(HOST, "say", {"seat": 1, "text": "Hello"})
    table.command(HOST, "new", {"campaign": "runaway-bestiary", "mode": "multiplayer"})
    gate.set()
    assert table.idle(10)
    assert table.game.phase == "lobby" and table.game.log == []


def test_a_job_that_trips_shows_a_toast_and_opens_the_floor(made, monkeypatch):
    from game.table import jobs

    def broken(work, hero, text):
        raise RuntimeError("a bug")

    monkeypatch.setitem(jobs.JOBS, "player_says", broken)
    table = made()
    q = in_play(table)
    table.command(HOST, "say", {"seat": 1, "text": "Hello"})
    assert table.idle(10)
    assert any(b["kind"] == "toast" for b in beats_of(q))
    assert table.floor.view()["open"]
