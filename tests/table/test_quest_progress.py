"""Quests that finish and progress by quests (game/table/jobs.py settle, game/table/stage_quests.py): once a job
settles outside a fight, the open quests whose rule holds are done (a quiet quest_done beat each), then the zones whose
`opens` holds open, the heroes whose milestone is due level up, and a cutscene whose `when` holds plays. Real content
with quests, zones, levels and a cutscene changed in the test; the Dappled Downs' own act is unchanged."""

from dataclasses import replace

from game.table import jobs, triggers
from game.table.setup import new_game
from tests.table.act_rules import act_content, stage_of
from tests.table.real_world import kinds_of, real_content, real_stage

QUESTS = (
    {"id": "thieves", "name": "The pie thieves", "summary": "Stop Nib and Gorp.", "done": {"gone": ["nib", "gorp"]}},
    {"id": "below", "name": "Below", "summary": "Go down the well.", "done": {"enter": "underburrow"}},
    {"id": "tale", "name": "A tale", "summary": "Hear it.", "hidden": True, "done": {"told": True}},
)
ZONES = (
    {"zone": "thimblewick", "opens": "start", "start": True},
    {"zone": "underburrow", "opens": {"quest": "thieves"}},
)
LEVELS = ({"level": 2, "quest": "thieves"},)


class Work:
    """Enough of the director's Work for settle outside a fight (game/table/director.py)."""

    def __init__(self, stage):
        self.stage = stage

    @property
    def game(self):
        return self.stage.game

    @property
    def content(self):
        return self.stage.content

    def publish(self):
        pass


def stage_with(**changes):
    content = act_content(quests=QUESTS, zones=ZONES, levels=LEVELS, **changes)
    stage = stage_of(content)
    stage.game.quests = {"thieves": "open", "below": "open"}
    stage.game.zones_open = ["thimblewick"]
    return stage


def test_a_quest_is_done_when_its_rule_holds_and_opens_a_zone_and_a_level_after_it():
    stage = stage_with()
    jobs.settle(Work(stage), None)
    assert stage.take() == []  # nothing holds yet
    stage.game.figures["nib"].status = stage.game.figures["gorp"].status = "slain"
    jobs.settle(Work(stage), None)
    events = stage.take()
    assert kinds_of(events)[:4] == ["quest_done", "zone_open", "level_up", "level_up"]
    assert events[0]["quest"] == "thieves" and events[0]["name"] == "The pie thieves"
    quest = next(q for q in events[0]["state"]["quests"] if q["id"] == "thieves")
    assert quest["name"] == "The pie thieves" and quest["state"] == "done"
    assert stage.game.quests["thieves"] == "done" and "underburrow" in stage.game.zones_open


def test_a_quest_is_done_once_only():
    stage = stage_with()
    stage.game.figures["nib"].status = stage.game.figures["gorp"].status = "caught"
    jobs.settle(Work(stage), None)
    stage.take()
    jobs.settle(Work(stage), None)
    assert "quest_done" not in kinds_of(stage.take())


def test_a_cutscene_plays_when_its_quest_is_done():
    scene = real_content().act.cutscenes[0]
    content = act_content(quests=QUESTS, cutscenes=(replace(scene, id="after", when={"quest": "thieves"}),))
    game = new_game(content, "g-1")
    assert triggers.due(game, content, "settle") is None
    game.quests["thieves"] = "done"
    assert triggers.due(game, content, "settle").id == "after"
    assert triggers.due(game, content, "move").id == "after" and triggers.due(game, content, "begin") is None


def test_the_dappled_downs_quests_stay_open_for_ever_and_its_zones_open_by_pages():
    stage = real_stage()
    stage.game.quests = {q["id"]: "open" for q in stage.content.act.quests if not q.get("hidden")}
    stage.game.zones_open = ["thimblewick", "underburrow"]
    stage.game.figures["nib"].status = stage.game.figures["gorp"].status = "caught"
    stage.game.pages = ["kobold", "mimic"]
    jobs.settle(Work(stage), None)
    events = kinds_of(stage.take())
    assert "quest_done" not in events and set(stage.game.quests.values()) == {"open"}
    assert "zone_open" not in events  # glimmerwood opens at 2 pages, but it is not built
