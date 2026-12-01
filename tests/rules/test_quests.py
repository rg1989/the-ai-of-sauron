"""Quests that finish (game/rules/quests.py): a quest's `done` rule, checked by the game; the DM's quest act's rule;
progress by pages, a zone entered or a quest done. Real content: Roman and Nina beside Nib and Gorp in Well Lane,
with quests made in the test."""

from game.rules import quests
from game.state.model import Held
from tests.table.act_rules import act_content
from tests.table.real_world import real_game

QUESTS = (
    {"id": "thieves", "name": "The pie thieves", "summary": "Stop Nib and Gorp.", "done": {"gone": ["nib", "gorp"]}},
    {"id": "well", "name": "Down the well", "summary": "Go below.", "done": {"enter": "underburrow"}},
    {"id": "pies", "name": "Two pies", "summary": "Hold two pies.", "done": {"holds": ["pie", "pie"]}},
    {"id": "both", "name": "Both", "summary": "The thieves and the well.", "done": {"quests": ["thieves", "well"]}},
    {"id": "secret", "name": "A secret", "summary": "Nib's secret.", "hidden": True, "done": {"told": True}},
    {"id": "talk", "name": "Talk", "summary": "Talk to Maple.", "done": {"told": True}},
    {"id": "kobolds", "name": "Two kobolds", "summary": "Any two kobolds.", "done": {"gone": ["kobold", "kobold"]}},
    {"id": "forever", "name": "For ever", "summary": "Never done."},
    {
        "id": "hidden-well",
        "name": "Hidden well",
        "summary": "Hidden.",
        "hidden": True,
        "done": {"enter": "underburrow"},
    },
)
CONTENT = act_content(quests=QUESTS)


def game_with_quests():
    game = real_game()
    game.quests = {q["id"]: "open" for q in QUESTS if not q.get("hidden")}
    return game


def test_a_gone_rule_holds_once_every_figure_is_caught_slain_or_rested():
    game = game_with_quests()
    game.figures["nib"].status = "slain"
    assert quests.finish(game, CONTENT) == []
    game.figures["gorp"].status = "caught"
    assert quests.finish(game, CONTENT)[0] == "thieves"
    assert game.quests["thieves"] == "done"


def test_a_kind_in_a_gone_rule_counts_one_figure_of_that_kind_each_time_it_is_named():
    game = game_with_quests()
    game.figures["nib"].status = "rested"
    assert "kobolds" not in quests.finish(game, CONTENT)
    game.figures["snikk"].status = "slain"
    assert "kobolds" in quests.finish(game, CONTENT)


def test_an_enter_rule_holds_once_the_party_has_been_there():
    game = game_with_quests()
    assert "well" not in quests.finish(game, CONTENT)
    game.known["underburrow"] = "00"
    assert quests.finish(game, CONTENT) == ["well"]


def test_a_holds_rule_counts_what_the_heroes_hold_wear_and_carry_between_them():
    game = game_with_quests()
    game.figures["roman"].pack.append(Held("pie"))
    assert "pies" not in quests.finish(game, CONTENT)
    game.figures["nina"].holds["left"] = Held("pie")
    assert "pies" in quests.finish(game, CONTENT)


def test_a_quests_rule_finishes_in_the_same_look_as_the_quests_it_names():
    game = game_with_quests()
    game.figures["nib"].status = game.figures["gorp"].status = "slain"
    game.known["underburrow"] = "00"
    found = quests.finish(game, CONTENT)
    assert found[:2] == ["thieves", "well"] and found[-1] == "both"  # both: in the next look of the same call


def test_told_and_ruleless_quests_never_finish_by_themselves_and_a_hidden_one_waits():
    game = game_with_quests()
    game.known["underburrow"] = "00"
    found = quests.finish(game, CONTENT)
    assert "talk" not in found and "forever" not in found and "hidden-well" not in found
    assert "hidden-well" not in game.quests


def test_the_dm_opens_a_hidden_quest_and_finishes_a_told_one_and_nothing_else():
    game = game_with_quests()
    assert quests.why_not(game, CONTENT, "secret", "open") is None
    assert quests.why_not(game, CONTENT, "talk", "done") is None
    assert "already open" in quests.why_not(game, CONTENT, "talk", "open")
    assert "not hidden" in quests.why_not(act_game(), CONTENT, "talk", "open")
    assert "the game marks it done" in quests.why_not(game, CONTENT, "thieves", "done")
    assert "not open" in quests.why_not(game, CONTENT, "secret", "done")
    assert "no quest" in quests.why_not(game, CONTENT, "dragon", "open")
    game.quests["talk"] = "done"
    assert "already done" in quests.why_not(game, CONTENT, "talk", "done")


def act_game():
    game = game_with_quests()
    del game.quests["talk"]
    return game


def test_an_act_lets_the_dm_change_quests_only_when_its_quests_finish():
    assert quests.changeable(CONTENT)
    assert not quests.changeable(act_content())  # the Dappled Downs: no quest has a done rule


def test_progress_by_pages_by_a_zone_entered_or_by_a_quest_done():
    game = game_with_quests()
    assert not quests.progress(game, {"pages": 1}) and not quests.progress(game, {"quest": "talk"})
    game.pages.append("kobold")
    game.quests["talk"] = "done"
    assert quests.progress(game, {"pages": 1}) and quests.progress(game, {"quest": "talk"})
    assert quests.progress(game, {"enter": "thimblewick"}) and not quests.progress(game, {"enter": "underburrow"})
    assert not quests.progress(game, {"start": True})
