"""The snapshot's quests (docs/contracts.md section 2): the quests the party knows, open or done, in the act's order,
each with its name and summary for the quest list on the screen; a hidden quest the DM has not opened is not
sent. And the heroes' portraits: one picture a ready hero (its own `portrait`, else today's folder)."""

from dataclasses import replace

from game.state.view import snapshot
from tests.table.act_rules import act_content
from tests.table.real_world import real_game

FLOOR = {"open": True, "why": "", "busy": None}
QUESTS = (
    {"id": "first", "name": "The first", "summary": "Do the first thing.", "giver": None, "hidden": False},
    {"id": "second", "name": "The second", "summary": "Then the second.", "giver": None, "hidden": False},
    {"id": "secret", "name": "The secret", "summary": "Nobody knows.", "giver": None, "hidden": True},
)


def test_the_known_quests_are_sent_with_their_summaries_and_the_hidden_one_is_not():
    game = real_game()
    game.quests = {"second": "done", "first": "open"}
    sent = snapshot(game, act_content(quests=QUESTS), FLOOR, set())["quests"]
    assert sent == [
        {"id": "first", "name": "The first", "summary": "Do the first thing.", "state": "open"},
        {"id": "second", "name": "The second", "summary": "Then the second.", "state": "done"},
    ]


def test_an_opened_hidden_quest_is_sent():
    game = real_game()
    game.quests = {"secret": "open"}
    sent = snapshot(game, act_content(quests=QUESTS), FLOOR, set())["quests"]
    assert [q["id"] for q in sent] == ["secret"] and sent[0]["summary"] == "Nobody knows."


def test_each_ready_hero_has_a_portrait_under_art():
    content = act_content()
    portraits = snapshot(real_game(), content, FLOOR, set())["portraits"]
    assert set(portraits) == set(content.act.ready_heroes)
    assert portraits["roman"] == "/art/portraits/runaway-bestiary/roman.jpg"


def test_a_hero_may_name_its_own_portrait():
    content = act_content()
    heroes = {**content.heroes, "nina": {**content.heroes["nina"], "portrait": "art/portraits/vale/nina.jpg"}}
    portraits = snapshot(real_game(), replace(content, heroes=heroes), FLOOR, set())["portraits"]
    assert portraits["nina"] == "/art/portraits/vale/nina.jpg"
    assert portraits["roman"] == "/art/portraits/runaway-bestiary/roman.jpg"
