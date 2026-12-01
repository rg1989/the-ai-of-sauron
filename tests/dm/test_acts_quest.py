"""The DM's quest act {id, state} (game/dm/acts/quest.py): it opens a hidden quest the heroes just learned of, or
finishes an open quest whose rule is {"told": true}; anything else is refused with the reason. An act whose quests
never finish (the Dappled Downs) is not offered it: it reads and plays as before. Real content, quests of the test."""

import pytest

from game.dm import acts
from game.dm.acts.base import Ctx
from game.dm.prompt import system_prompt, turn_prompt
from game.table.refusal import Refused
from tests.dm.fixtures import CONTENT
from tests.table.act_rules import act_content, stage_of
from tests.table.real_world import kinds_of, real_stage

QUESTS = (
    {"id": "secret", "name": "Nib's secret", "summary": "Where the pies go.", "hidden": True, "done": {"told": True}},
    {"id": "maple", "name": "Ask Maple", "summary": "Talk to the baker.", "done": {"told": True}},
    {"id": "thieves", "name": "The thieves", "summary": "Stop them.", "done": {"gone": ["nib", "gorp"]}},
)


def stage_with_quests():
    stage = stage_of(act_content(quests=QUESTS))
    stage.game.quests = {"maple": "open", "thieves": "open"}
    return stage


def do(stage, fields, hero="roman") -> Ctx:
    ctx = Ctx(hero=hero)
    acts.apply(stage, "quest", fields, ctx)
    return ctx


def test_the_dm_opens_a_hidden_quest_with_one_quiet_beat():
    stage = stage_with_quests()
    do(stage, {"id": "secret", "state": "open"})
    assert stage.game.quests["secret"] == "open"
    beat = stage.take()[-1]
    assert beat["what"] == "quest_open" and beat["quest"] == "secret" and beat["name"] == "Nib's secret"
    quest = next(q for q in beat["state"]["quests"] if q["id"] == "secret")
    assert quest["name"] == "Nib's secret" and quest["state"] == "open"


def test_the_dm_finishes_a_told_quest():
    stage = stage_with_quests()
    do(stage, {"id": "maple", "state": "done"})
    assert stage.game.quests["maple"] == "done"
    assert kinds_of(stage.take()) == ["quest_done"]


def test_a_quest_the_game_finishes_by_its_rule_is_refused():
    with pytest.raises(Refused, match="marks it done itself"):
        do(stage_with_quests(), {"id": "thieves", "state": "done"})


def test_an_unknown_or_a_hidden_quest_cannot_be_finished():
    with pytest.raises(Refused, match="no quest 'dragon'"):
        do(stage_with_quests(), {"id": "dragon", "state": "open"})
    with pytest.raises(Refused, match="not open"):
        do(stage_with_quests(), {"id": "secret", "state": "done"})


def test_an_act_whose_quests_never_finish_refuses_the_act_and_never_offers_it():
    with pytest.raises(Refused, match="quests are not changed"):
        do(real_stage(), {"id": "pie-panic", "state": "done"})
    assert "- quest {" not in system_prompt(CONTENT)


def test_an_act_whose_quests_finish_offers_the_act_and_lists_its_quests_by_id():
    content = act_content(quests=QUESTS)
    assert "- quest {id, state}: " in system_prompt(content)
    stage = stage_with_quests()
    text = turn_prompt(stage.game, content, None)
    assert "- maple: Ask Maple: Talk to the baker. (done when you say so: quest, state done)" in text
    assert "HIDDEN QUESTS" in text and "- secret: Nib's secret: Where the pies go." in text
    stage.game.quests["maple"] = "done"
    assert "DONE QUESTS: Ask Maple." in turn_prompt(stage.game, content, None)


def test_the_first_campaign_s_quest_list_reads_as_before():
    stage = real_stage()
    text = turn_prompt(stage.game, stage.content, None)
    assert "OPEN QUESTS:\n- Pie Panic: " in text and "HIDDEN QUESTS" not in text


def test_an_engine_ask_cannot_change_a_quest():
    with pytest.raises(Refused, match="only say"):
        do(stage_with_quests(), {"id": "maple", "state": "done"}, hero=None)
