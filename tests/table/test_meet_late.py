"""The lord at the door fired on the second walk near Abram, not the first (churchyard play1, beats 169 to 229).
Why: an ambient life walk had taken Abram from his post (L12) to I11, five squares from where Nina's walk ended
(N12), so the meeting was not due after her walk; the next life round walked him back within four squares, and
nothing looked at the triggers after a life round, so the scene waited for her next (empty) walk. Now a life round
after which a meeting is due runs the same job as a hostile's notice (`life_noticed`), whose settle plays it."""

from game.rules.grid import parse_cell
from game.table import life as life_module
from game.table import triggers
from tests.table.life_tables import life_table
from tests.table.real_world import ROOT, all_known
from tests.table.tables import close
from tests.table.test_kind_worlds_play import stage_of

POST = parse_cell("L12")  # Abram by the fire, as the act places him


def inn_stage():
    stage = stage_of(ROOT, "the-invitation", "karnholt", {"krug-fernhollow": "AI13", "nina": "AI12"})
    stage.game.quests["hunters-tools"] = "done"
    stage.game.known["karnholt"] = all_known(stage.content.zones["karnholt"])
    return stage


def walk_in(stage):
    stage.walk("nina", (17, 11))
    stage.walk("nina", (13, 11))
    stage.take()


def test_a_walk_near_abram_at_his_post_plays_the_lord_at_once():
    stage = inn_stage()
    assert stage.game.figures["abram"].cell == POST
    walk_in(stage)
    assert triggers.due(stage.game, stage.content, "move").id == "lord-at-the-door"


def test_abram_walked_off_by_his_life_is_met_when_his_life_brings_him_back():
    stage = inn_stage()
    stage.game.figures["abram"].cell = parse_cell("I11")  # where the life walk of play1 left him (seq 169)
    walk_in(stage)
    assert triggers.due(stage.game, stage.content, "move") is None  # five squares: not met yet
    stage.game.figures["abram"].cell = POST  # the next life round walks him back
    assert triggers.due(stage.game, stage.content, "settle").id == "lord-at-the-door"


def test_a_life_round_after_which_a_meeting_is_due_runs_the_job_that_plays_it(tmp_path, monkeypatch):
    table, _ = life_table(tmp_path, noticed=("pie-thieves",))
    queued = []
    table.run = lambda job, reason="dm", *args: queued.append((job, reason))
    monkeypatch.setattr(life_module.notice, "noticed", lambda game, content: [])
    monkeypatch.setattr(life_module.triggers, "due", lambda game, content, moment: object())
    try:
        with table.lock:
            table.life._notice()
        assert queued == [("life_noticed", "dm")]
    finally:
        close(table)


def test_no_meeting_due_and_nobody_noticing_runs_no_job(tmp_path, monkeypatch):
    table, _ = life_table(tmp_path, noticed=("pie-thieves",))
    queued = []
    table.run = lambda job, reason="dm", *args: queued.append((job, reason))
    monkeypatch.setattr(life_module.notice, "noticed", lambda game, content: [])
    monkeypatch.setattr(life_module.triggers, "due", lambda game, content, moment: None)
    try:
        with table.lock:
            table.life._notice()
        assert queued == []
    finally:
        close(table)
