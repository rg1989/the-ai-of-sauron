"""The fix round's content rules (game/content/check_gear.py): an inventory count is a whole number of 1 or more; a
weapon's `ammo` names an item; a hero who carries a bow carries its ammunition; a kind's `immune` and `resist` name
damage types and its `blindsight` is a number of squares."""

import copy
from dataclasses import replace

from game.content.check_gear import problems
from tests.table.real_world import real_content


def test_the_real_content_has_no_gear_problems():
    assert problems(real_content()) == []


def test_a_bad_count_and_a_bow_without_arrows_are_problems():
    content = real_content()
    krug = copy.deepcopy(content.heroes["krug-fernhollow"])
    krug["inventory"] = [e for e in krug["inventory"] if e["item"] != "arrow"] + [{"item": "spear", "count": 0}]
    found = problems(replace(content, heroes={**content.heroes, "krug-fernhollow": krug}))
    assert found == [
        "hero krug-fernhollow: inventory spear count 0 is not a whole number of 1 or more",
        "hero krug-fernhollow: carries a longbow but no arrow",
        "hero krug-fernhollow: carries a shortbow but no arrow",
    ]


def test_a_heros_focus_is_an_item_the_hero_starts_with():
    content = real_content()
    roman = {**content.heroes["roman"], "focus": "longbow"}
    found = problems(replace(content, heroes={**content.heroes, "roman": roman}))
    assert found == ["hero roman: focus longbow is not in the inventory"]


def test_a_kind_with_an_unknown_damage_type_or_a_bad_blindsight_is_a_problem():
    content = real_content()
    cube = {**content.kinds["gelatinous-cube"], "immune": ["acidd"], "blindsight": "far"}
    found = problems(replace(content, kinds={**content.kinds, "gelatinous-cube": cube}))
    assert found == [
        "kind gelatinous-cube: immune acidd is not a damage type",
        "kind gelatinous-cube: blindsight far is not a number of squares",
    ]


def test_an_ammo_that_is_no_item_is_a_problem():
    content = real_content()
    bow = copy.deepcopy(content.items["longbow"])
    bow["stats"]["ammo"] = "bolt"
    found = problems(replace(content, items={**content.items, "longbow": bow}))
    assert "item longbow: ammo bolt is not in catalog/items.json" in found
