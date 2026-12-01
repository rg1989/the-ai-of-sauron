"""The difficulty command (docs/SPEC.md section 5a, docs/contracts.md section 4): POST /api/difficulty {level}.

- Host only (403, "Only the host can do that."); an unknown or missing level is refused with a reason (400).
- Allowed at any time: in the lobby, in play, in a fight and while the floor is closed.
- A change is one state beat {"what": "difficulty", "level"} with the snapshot after it; it holds from the next
  roll, and a job that runs while it is made keeps it when it publishes; the DM's answer that was running rolls at
  it, and none of that answer's beats shows the old level.
- A new game starts at "story"; a saved lobby keeps its level; New game keeps the table's level.
"""

import threading

import pytest

from game.state.model import Fight
from game.table import setup
from game.table.director import Work
from game.table.errors import Refused
from game.table.identity import Player
from tests.table.real_world import real_content, real_game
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


class Gated(Echo):
    def __init__(self, gate, *replies):
        super().__init__(*replies)
        self.gate = gate
        self.waiting = threading.Event()

    def reply(self, system, user):
        self.waiting.set()
        self.gate.wait(10)
        return super().reply(system, user)


def refusal(table, player, **args) -> Refused:
    with pytest.raises(Refused) as refused:
        table.command(player, "difficulty", args)
    return refused.value


def in_play(table):
    table.game = real_game()
    table.game.host = "host"
    table.subscribe(HOST)
    table.subscribe(P2)
    return table.game


def test_a_new_game_starts_at_story():
    assert setup.new_game(real_content(), "g-1").difficulty == "story"


def test_a_saved_lobby_loads_as_the_menu_and_keeps_its_level():
    game = setup.new_game(real_content(), "g-1")
    game.difficulty = "hard"
    started = setup.at_start(game)
    assert started.phase == "menu" and started.difficulty == "hard"


def test_only_the_host_sets_the_level(made):
    table = made()
    in_play(table)
    refused = refusal(table, P2, level="easy")
    assert refused.status == 403 and refused.reason == "Only the host can do that."
    assert table.game.difficulty == "story"


def test_an_unknown_or_missing_level_is_refused_with_a_reason(made):
    table = made()
    in_play(table)
    refused = refusal(table, HOST, level="nightmare")
    assert refused.status == 400 and "Story, Easy, Standard or Hard" in refused.reason
    assert refusal(table, HOST).status == 400
    assert table.game.difficulty == "story"


def test_in_the_lobby_the_host_sets_it_and_the_snapshot_shows_it(made):
    table = made()
    table.subscribe(HOST)
    assert table.game.phase == "lobby" and table.game.difficulty == "story"
    table.command(HOST, "difficulty", {"level": "easy"})
    assert table.game.difficulty == "easy"
    assert table.state(HOST)["difficulty"]["level"] == "easy"


def test_a_change_is_one_state_beat_named_difficulty_with_the_level(made):
    table = made()
    in_play(table)
    before = table.beats.last_seq()
    table.command(HOST, "difficulty", {"level": "hard"})
    beats = [b for b in table.beats.log() if b["seq"] > before]
    assert [(b["kind"], b.get("what"), b.get("level")) for b in beats] == [("state", "difficulty", "hard")]
    shown = beats[0]["state"]
    assert shown["difficulty"]["level"] == "hard"
    assert next(f for f in shown["figures"] if f["id"] == "nib")["ac"] == 14


def test_the_level_it_already_has_makes_no_beat(made):
    # two tabs of the host, or a second press: no second "Difficulty: Hard" note on every screen
    table = made()
    in_play(table)
    table.command(HOST, "difficulty", {"level": "hard"})
    before = table.beats.last_seq()
    table.command(HOST, "difficulty", {"level": "hard"})
    assert table.beats.last_seq() == before and table.game.difficulty == "hard"


def test_it_is_allowed_in_a_fight_and_while_the_floor_is_closed(made):
    table = made()
    game = in_play(table)
    game.fight = Fight(order=["nib", "roman", "nina", "gorp"], move_left=6)
    table.floor.busy("turn", "Nib is taking a turn.")
    table.command(HOST, "difficulty", {"level": "easy"})
    assert table.game.difficulty == "easy"
    assert not table.floor.view()["open"]


def test_a_change_in_mid_fight_holds_from_the_next_roll(made):
    table = made()
    game = in_play(table)
    game.fight = Fight(order=["roman", "nib", "nina", "gorp"], move_left=7)
    table.command(HOST, "difficulty", {"level": "hard"})
    before = table.beats.last_seq()
    table.command(HOST, "attack", {"seat": 1, "target": "nib"})
    roll = next(b for b in table.beats.log() if b["seq"] > before and b["kind"] == "roll")
    assert roll["against"] == "AC 14" and roll["bonus"] == 1  # Roman's quarterstaff +1: a hero keeps his own


def test_a_level_set_while_a_job_runs_survives_its_publish(made):
    gate = threading.Event()
    table = made(brain=Gated(gate))
    in_play(table)
    table.command(P2, "say", {"seat": 2, "text": "Hello"})
    assert table.brain.waiting.wait(10)
    table.command(HOST, "difficulty", {"level": "hard"})
    gate.set()
    assert table.idle(10)
    assert table.game.difficulty == "hard"
    assert table.state(HOST)["difficulty"]["level"] == "hard"


def _attack_while_the_dm_answers(made, fight=None):
    """Roman asks to hit Nib; the host sets Hard while the DM's brain is still answering. The beats after it."""
    gate = threading.Event()
    blow = reply(say("narrator", "Roman swings at Nib!"), do("attack", by="roman", target="nib"), uses_action=True)
    table = made(brain=Gated(gate, blow))
    game = in_play(table)
    game.fight = fight
    table.command(HOST, "say", {"seat": 1, "text": "I hit Nib with my staff"})
    assert table.brain.waiting.wait(10)
    table.command(HOST, "difficulty", {"level": "hard"})
    after = table.beats.last_seq()
    gate.set()
    assert table.idle(10)
    return [b for b in table.beats.log() if b["seq"] > after]


def test_the_dms_roll_after_a_change_while_it_answers_is_at_the_new_level(made):
    beats = _attack_while_the_dm_answers(made)
    roll = next(b for b in beats if b["kind"] == "roll")
    assert roll["against"] == "AC 14"
    levels = [b["state"]["difficulty"]["level"] for b in beats if b.get("state")]
    assert levels and set(levels) == {"hard"}


def test_a_blow_in_an_open_fight_after_a_change_while_the_dm_answers_is_at_the_new_level(made):
    beats = _attack_while_the_dm_answers(made, Fight(order=["roman", "nib", "nina", "gorp"], move_left=7))
    roll = next(b for b in beats if b["kind"] == "roll")
    assert roll["against"] == "AC 14"
    levels = [b["state"]["difficulty"]["level"] for b in beats if b.get("state")]
    assert levels and set(levels) == {"hard"}


def test_a_running_job_rolls_at_the_new_level_after_its_next_publish(made):
    table = made()
    in_play(table)
    work = Work(table, table.generation)
    table.command(HOST, "difficulty", {"level": "easy"})
    assert work.game.difficulty == "story"  # the job's copy was taken before the change
    work.busy("turn", "Nib is taking a turn.")
    assert work.game.difficulty == "easy"


def test_new_game_keeps_the_tables_level(made):
    table = made()
    in_play(table)
    table.command(HOST, "difficulty", {"level": "easy"})
    table.command(HOST, "new", {"campaign": "runaway-bestiary", "mode": "multiplayer"})
    assert table.game.phase == "lobby" and table.game.difficulty == "easy"
