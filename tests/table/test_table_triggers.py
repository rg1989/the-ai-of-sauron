"""Cutscene triggers (game/table/triggers.py): start, enter, meet, pages, quest; each fires once."""

from game.table.setup import new_game
from game.table.triggers import TRIGGERS, due
from tests.table.real_world import real_content, real_game


def test_the_start_cutscene_is_due_at_begin_and_only_once():
    content = real_content()
    game = new_game(content, "g-1")
    assert due(game, content, "begin").id == "great-sneeze"
    game.played.append("great-sneeze")
    assert due(game, content, "begin") is None


def test_an_enter_cutscene_is_due_on_arrival_in_its_zone():
    content = real_content()
    game = real_game()
    assert due(game, content, "arrive") is None
    game.zone = "underburrow"
    assert due(game, content, "arrive").id == "toll-gate"


def test_a_meet_cutscene_is_due_when_a_hero_comes_near_the_person():
    content = real_content()
    game = real_game({"roman": "AB30", "nina": "J23"})
    assert due(game, content, "move").id == "grand-pie"
    game = real_game()
    assert due(game, content, "move") is None


def test_a_meet_cutscene_is_not_due_in_a_fight():
    content = real_content()
    game = real_game({"roman": "AB30", "nina": "J23"})
    game.fight = object()
    assert due(game, content, "move") is None


def test_pages_fire_when_enough_kinds_are_home():
    fires = TRIGGERS["pages"].fires
    content = real_content()
    game = real_game()
    assert not fires(game, content, 2)
    game.pages = ["kobold", "mimic"]
    assert fires(game, content, 2)


def test_every_trigger_names_the_moments_it_is_looked_at():
    assert set(TRIGGERS) == {"start", "enter", "meet", "pages", "quest", "in"}
    for trigger in TRIGGERS.values():
        assert trigger.moments
