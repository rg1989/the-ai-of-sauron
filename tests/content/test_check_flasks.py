"""The check of a kind's tags and an item's thrown_at (game/content/check_flasks.py)."""

from dataclasses import replace

from game.content import check_flasks
from tests.table.real_world import real_content

GOOD = {"tags": ["undead"], "damage": "2d8", "type": "radiant", "range": 4}


def with_item(rule):
    content = real_content()
    items = {**content.items, "flask": {"name": "flask", "stats": {"thrown_at": rule}}}
    return replace(content, items=items)


def test_a_sound_rule_and_the_real_content_pass():
    assert check_flasks.problems(real_content()) == []
    assert check_flasks.problems(with_item(GOOD)) == []


def test_a_bad_rule_is_named():
    bad = {"tags": "undead", "damage": "lots", "type": "", "range": 0}
    assert check_flasks.problems(with_item(bad)) == [
        "item flask: thrown_at tags is a list of plain words, not 'undead'",
        "item flask: thrown_at damage is dice (2d8), not 'lots'",
        "item flask: thrown_at type is a damage type (radiant)",
        "item flask: thrown_at range is a number of squares from 1, not 0",
    ]


def test_a_bad_kind_tag_is_named():
    content = real_content()
    kinds = {**content.kinds, "kobold": {**content.kinds["kobold"], "tags": ["Un Dead"]}}
    assert check_flasks.problems(replace(content, kinds=kinds)) == [
        "kind kobold: tags is a list of plain words (undead), not ['Un Dead']"
    ]
