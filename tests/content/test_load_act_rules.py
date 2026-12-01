"""An act file's rules (package C) load and pass the whole check, on a content tree written in tmp_path: `defeat`,
a quest's `done`, a zone that opens by a quest, a quest milestone, a quest cutscene trigger and a `refuge`. An act
that names none of them loads with today's rules."""

from game.content.check import check
from game.content.load import load
from tests.content.test_check import change_act, one, problems


def dark(act: dict) -> None:
    act["defeat"] = "slay"
    act["quests"][0]["done"] = {"gone": ["nib"]}
    act["quests"].append(
        {"id": "stump", "name": "The stump", "summary": "Sit.", "hidden": True, "done": {"told": True}}
    )
    act["zones"][2]["opens"] = {"quest": "pies"}
    act["levels"] = [{"level": 2, "quest": "pies"}]
    act["refuge"] = {"zone": "meadow", "place": "The old stump", "line": "You wake by the stump, cold."}


def test_an_act_with_no_rules_loads_with_today_s(tree):
    act = load(tree[0]).act
    assert act.defeat == "catch" and act.refuge is None
    assert all("done" not in quest for quest in act.quests)


def test_a_dark_act_s_rules_load_and_pass_the_whole_check(tree):
    change_act(tree, dark)
    act = load(tree[0]).act
    assert act.defeat == "slay" and act.refuge["place"] == "The old stump"
    assert act.quests[0]["done"] == {"gone": ["nib"]} and act.levels == ({"level": 2, "quest": "pies"},)
    assert problems(tree) == []


def test_the_whole_check_runs_each_new_check(tree):
    change_act(tree, lambda act: act.update(defeat="kill"))
    one(tree, 'defeat is "catch" or "slay"')
    change_act(tree, lambda act: act.update(defeat="slay", refuge={"zone": "forest", "place": "x", "line": "y"}))
    one(tree, "refuge: zone forest is no built zone")
    change_act(tree, lambda act: act.update(refuge=None, levels=[{"level": 2, "quest": "nope"}]))
    one(tree, "nope is no quest of the act")
    change_act(tree, lambda act: act.update(levels=[]) or act["quests"][0].update(done={"enter": "forest"}))
    one(tree, "forest is no built zone of the act")
    found = check(load(tree[0]), tree[1])
    assert len(found) == 1
