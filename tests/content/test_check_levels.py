"""The act's level milestones are ones the game can give (game/content/check_levels.py)."""

from dataclasses import replace

from game.content.check_levels import problems
from tests.table.real_world import real_content


def with_levels(*stones) -> object:
    content = real_content()
    return replace(content, act=replace(content.act, levels=tuple(stones)))


def test_the_real_milestones_are_sound():
    assert problems(real_content()) == []


def test_levels_go_one_at_a_time_from_2():
    found = problems(with_levels({"level": 3, "pages": 1}))
    assert found == ["act runaway-bestiary: level milestone {'level': 3, 'pages': 1}: the levels go 2, 3, 4 in order "
                     "(one at a time, 4 at most)"]  # fmt: skip


def test_a_milestone_names_pages_or_a_zone_of_the_act():
    assert "one of pages, enter or quest" in problems(with_levels({"level": 2}))[0]
    assert "no zone of the act" in problems(with_levels({"level": 2, "enter": "moon"}))[0]
    assert "whole number" in problems(with_levels({"level": 2, "pages": 0}))[0]


def test_page_counts_grow():
    found = problems(with_levels({"level": 2, "pages": 3}, {"level": 3, "pages": 1}))
    assert found == ["act runaway-bestiary: the level milestones' page counts must grow"]


def test_a_class_without_its_table_is_a_problem():
    content = with_levels({"level": 2, "pages": 1})
    classes = {**content.rules["classes"], "wizard": {**content.rules["classes"]["wizard"], "levels": {"1": []}}}
    found = problems(replace(content, rules={**content.rules, "classes": classes}))
    assert found == ["class wizard: no class table for level 2 (content/rules/classes.json)"]
