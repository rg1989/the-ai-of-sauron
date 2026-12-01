"""The story moves a person, in code (churchyard notes: Lady Sabine's move from the inn to the crypt hung on a house
rule, and "The crypt opens" could play at the inn). A person of an act may say `"moves": [{"when": {"quest":
"<id>"}, "zone": "<zone>", "cell": "<cell>"}]`: once the rule holds (when quests finish, in settle) the game moves
the figure there, once: out through the nearest way out when a hero sees it (a flee cue), else at once, with a quiet
`story_move` beat; the BOARD tells the DM where they went. A cutscene's `"in": "<zone>"` plays only there."""

from game.rules.grid import parse_cell
from game.table import stage_story_moves, triggers
from game.table.jobs import settle
from tests.table.real_world import ROOT, all_known, kinds_of
from tests.table.test_kind_worlds_play import stage_of

CRYPT = parse_cell("AO8")


def karnholt(heroes):
    stage = stage_of(ROOT, "the-invitation", "karnholt", heroes)
    stage.game.known["karnholt"] = all_known(stage.content.zones["karnholt"])
    stage.game.zones_open.append("churchyard")
    return stage


FAR = {"krug-fernhollow": "AI13", "nina": "AI12"}  # by the church: nobody in the inn sees her
IN_THE_INN = {"krug-fernhollow": "N14", "nina": "M14"}  # beside her table


def test_sabine_goes_to_her_crypt_at_once_when_nobody_sees_her():
    stage = karnholt(FAR)
    stage.game.quests["guest-at-the-inn"] = "done"
    moved = stage_story_moves.run(stage)
    sabine = stage.game.figures["sabine"]
    assert (sabine.zone, sabine.cell) == ("churchyard", CRYPT)
    events = stage.take()
    assert kinds_of(events) == ["story_move"]
    assert events[0]["who"] == "sabine" and events[0]["zone"] == "churchyard" and events[0]["cell"] == "AO8"
    assert moved == ["Lady Sabine went to The churchyard."]
    assert stage.game.moved == ["sabine:0"]


def test_seen_she_walks_out_through_the_lych_gate_as_a_flee_is_shown():
    stage = karnholt(IN_THE_INN)
    stage.game.quests["guest-at-the-inn"] = "done"
    stage_story_moves.run(stage)
    events = stage.take()
    assert kinds_of(events) == ["flee", "story_move"]
    flee = events[0]
    assert flee["who"] == "sabine" and flee["exit"] in ([47, 17], [47, 18], [47, 19])  # AV18..AV20
    assert flee["path"][0] == [14, 12] and len(flee["path"]) > 10
    sabine = stage.game.figures["sabine"]
    assert (sabine.zone, sabine.cell) == ("churchyard", CRYPT)


def test_a_move_is_made_once():
    stage = karnholt(FAR)
    stage.game.quests["guest-at-the-inn"] = "done"
    stage_story_moves.run(stage)
    stage.take()
    stage.game.figures["sabine"].cell = parse_cell("AN9")
    assert stage_story_moves.run(stage) == [] and stage.take() == []
    assert stage.game.figures["sabine"].cell == parse_cell("AN9")


def test_nothing_moves_before_the_quest_is_done():
    stage = karnholt(FAR)
    assert stage_story_moves.run(stage) == [] and stage.game.moved == []
    assert stage.game.figures["sabine"].zone == "karnholt"


def test_a_person_already_in_that_zone_is_not_moved_again():
    stage = karnholt(FAR)
    sabine = stage.game.figures["sabine"]
    sabine.zone, sabine.cell = "churchyard", parse_cell("AN9")  # she fled there before (her flee rule)
    stage.game.quests["guest-at-the-inn"] = "done"
    assert stage_story_moves.run(stage) == [] and stage.take() == []
    assert sabine.cell == parse_cell("AN9") and stage.game.moved == ["sabine:0"]


def test_the_board_tells_the_dm_where_she_went():
    from game.dm.board_gone import gone_lines

    stage = karnholt(FAR)
    stage.game.quests["guest-at-the-inn"] = "done"
    stage_story_moves.run(stage)
    assert "- Lady Sabine (sabine): went to The churchyard; not here." in gone_lines(stage.game, stage.content)


class Work:
    def __init__(self, stage):
        self.stage, self.content = stage, stage.content

    @property
    def game(self):
        return self.stage.game

    def publish(self):
        pass


def test_settle_makes_the_move_when_the_quest_is_done():
    stage = karnholt(FAR)
    stage.game.quests["guest-at-the-inn"] = "done"
    settle(Work(stage), None)
    assert stage.game.figures["sabine"].zone == "churchyard"


def test_the_crypt_opens_plays_only_in_the_churchyard():
    stage = karnholt({"krug-fernhollow": "N14", "nina": "M14"})
    stage.game.quests["varga-key"] = "done"
    assert triggers.due(stage.game, stage.content, "move") is None  # beside her at the inn: not here
    sabine = stage.game.figures["sabine"]
    for hero, cell in (("krug-fernhollow", "AO10"), ("nina", "AN10")):
        stage.game.figures[hero].zone, stage.game.figures[hero].cell = "churchyard", parse_cell(cell)
    sabine.zone, sabine.cell = "churchyard", CRYPT
    stage.game.zone = "churchyard"
    stage.game.known["churchyard"] = all_known(stage.content.zones["churchyard"])
    assert triggers.due(stage.game, stage.content, "move").id == "crypt-opens"


def test_the_act_moves_sabine_and_no_house_rule_asks_the_dm_to():
    stage = karnholt(FAR)
    sabine = stage.content.act.people["sabine"]
    assert sabine.moves == (
        {"when": {"quest": "guest-at-the-inn"}, "zone": "churchyard", "cell": CRYPT},
        {"when": {"quest": "varga-key"}, "zone": "churchyard", "cell": CRYPT},
    )
    scene = next(s for s in stage.content.act.cutscenes if s.id == "crypt-opens")
    assert scene.when == {"quest": "varga-key", "meet": "sabine", "in": "churchyard"}
    assert not any("flee sabine" in rule for rule in stage.content.act.house_rules)
