"""Beats: numbered story events (contracts section 3), a log of the last 300, and one queue per open stream."""

import queue
import threading

from game.state.model import Game
from game.table.beats import LOG_SIZE, Beats


def new_beats() -> tuple[Game, Beats]:
    game = Game(id="g-1", world="w", act="a", zone="z", v=7, seq=10)
    return game, Beats(lambda: game)


def test_make_numbers_beats_with_the_games_seq_and_v():
    game, beats = new_beats()
    first = beats.make("cue", cue="hit", who="nib")
    second = beats.make("state", state={"v": 7})
    assert first == {"seq": 11, "v": 7, "kind": "cue", "cue": "hit", "who": "nib"}
    assert second["seq"] == 12 and game.seq == 12


def test_the_game_ref_is_read_each_time():
    holder = {"game": Game(id="a", world="w", act="a", zone="z", seq=3)}
    beats = Beats(lambda: holder["game"])
    assert beats.make("state", state={})["seq"] == 4
    holder["game"] = Game(id="b", world="w", act="a", zone="z", seq=100)
    assert beats.make("state", state={})["seq"] == 101


def test_the_kind_constructors_follow_the_contract():
    _, beats = new_beats()
    line = beats.line("nib", "Nib", "Unhand that crust!", "squeaky", "/audio/g-1/11.wav", 2300)
    assert line == {
        "seq": 11,
        "v": 7,
        "kind": "line",
        "by": "nib",
        "name": "Nib",
        "text": "Unhand that crust!",
        "mood": "squeaky",
        "audio": "/audio/g-1/11.wav",
        "ms": 2300,
    }
    roll = beats.roll("roman", "attack", "Roman attacks Nib", [14], 5, 19, "AC 12", True, False, damage=6)
    assert roll["kind"] == "roll" and roll["total"] == 19 and roll["damage"] == 6 and roll["crit"] is False
    cue = beats.cue("walk", who="gorp", path=[[1, 2]])
    assert cue["kind"] == "cue" and cue["cue"] == "walk" and cue["path"] == [[1, 2]]
    scene = beats.cutscene(True, id="toll-gate", title="The Toll")
    assert scene["kind"] == "cutscene" and scene["on"] is True and scene["id"] == "toll-gate"
    state = beats.state({"v": 7})
    assert state["kind"] == "state" and state["state"] == {"v": 7}


def test_a_roll_without_damage_has_none():
    _, beats = new_beats()
    roll = beats.roll("nina", "persuasion", "Nina talks", [9], 3, 12, "DC 12", True, False)
    assert roll["damage"] is None


def test_publish_puts_each_beat_on_every_queue_in_order():
    _, beats = new_beats()
    one = beats.subscribe("host")
    two = beats.subscribe("dana")
    sent = [beats.cue("hit", who="nib"), beats.cue("drop", who="nib")]
    beats.publish(sent)
    for q in (one, two):
        assert [q.get_nowait()["cue"] for _ in range(2)] == ["hit", "drop"]
        assert q.empty()


def test_unsubscribe_stops_the_queue():
    _, beats = new_beats()
    q = beats.subscribe("host")
    beats.unsubscribe(q)
    beats.unsubscribe(q)  # twice is harmless
    beats.publish([beats.cue("hit", who="nib")])
    assert q.empty()
    assert beats.subscribers() == []


def test_subscribers_lists_who_is_listening():
    _, beats = new_beats()
    beats.subscribe("host")
    beats.subscribe("dana")
    beats.subscribe("dana")
    assert sorted(beats.subscribers()) == ["dana", "dana", "host"]


def test_the_log_keeps_the_last_300_beats():
    _, beats = new_beats()
    beats.publish([beats.cue("hit", who=str(i)) for i in range(LOG_SIZE + 5)])
    log = beats.log()
    assert LOG_SIZE == 300 and len(log) == LOG_SIZE
    assert log[0]["who"] == "5"


def test_recent_lines_are_the_last_lines_without_state():
    _, beats = new_beats()
    sent = []
    for i in range(5):
        line = beats.line("nib", "Nib", f"line {i}", "", None, 0)
        line["state"] = {"v": 1}
        sent += [line, beats.cue("hit", who="nib")]
    beats.publish(sent)
    recent = beats.recent_lines(3)
    assert [b["text"] for b in recent] == ["line 2", "line 3", "line 4"]
    assert all("state" not in b for b in recent)
    assert sent[0]["state"] == {"v": 1}  # the published beat itself is untouched


def test_reset_clears_the_log_but_keeps_listeners():
    _, beats = new_beats()
    q = beats.subscribe("host")
    beats.publish([beats.cue("hit", who="nib")])
    beats.reset()
    assert beats.log() == []
    beats.publish([beats.cue("miss", who="nib")])
    assert [q.get_nowait()["cue"] for _ in range(2)] == ["hit", "miss"]


def test_publishing_from_many_threads_loses_nothing():
    _, beats = new_beats()
    q = beats.subscribe("host")

    def send(n: int):
        for i in range(50):
            beats.publish([{"seq": n * 100 + i, "kind": "cue"}])

    threads = [threading.Thread(target=send, args=(n,)) for n in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    got = []
    while True:
        try:
            got.append(q.get_nowait())
        except queue.Empty:
            break
    assert len(got) == 200


def test_seq_keeps_rising_when_a_new_game_starts_at_zero():
    holder = {"game": Game(id="a", world="w", act="a", zone="z", seq=214)}
    beats = Beats(lambda: holder["game"])
    assert beats.make("state", state={})["seq"] == 215
    holder["game"] = Game(id="b", world="w", act="a", zone="z")  # seq 0
    beat = beats.make("cue", cue="walk")
    assert beat["seq"] == 216 and holder["game"].seq == 216


def test_seq_is_never_given_twice_when_an_older_copy_is_swapped_in():
    live = Game(id="a", world="w", act="a", zone="z", seq=10)
    holder = {"game": live}
    beats = Beats(lambda: holder["game"])
    copy = Game(id="a", world="w", act="a", zone="z", seq=10)  # a job's copy, taken at seq 10
    assert beats.make("state", state={})["seq"] == 11  # the ticker, on the live game
    holder["game"] = copy  # the job's batch swaps its copy in
    assert beats.make("line", by="nib")["seq"] == 12
    assert beats.last_seq() == 12


def test_reset_lifts_the_new_games_seq_so_a_snapshot_never_goes_back():
    holder = {"game": Game(id="a", world="w", act="a", zone="z", seq=214)}
    beats = Beats(lambda: holder["game"])
    beats.make("state", state={})
    holder["game"] = Game(id="b", world="w", act="a", zone="z")
    beats.reset()
    assert holder["game"].seq == 215
