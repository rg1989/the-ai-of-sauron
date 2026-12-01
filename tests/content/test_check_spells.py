"""A hero's spells are the book's (game/content/check_spells.py): the class table's cantrips and prepared spells, a
wizard's spellbook, the Magic Initiate feat's list and counts, and every spell named is in the catalogue."""

import copy
from dataclasses import replace

from game.content.check_spells import problems
from tests.table.real_world import real_content


def with_hero(hero: str, **changes) -> object:
    content = real_content()
    sheet = copy.deepcopy(content.heroes[hero])
    sheet["spells"] = {**sheet.get("spells", {}), **changes}
    return replace(content, heroes={**content.heroes, hero: sheet})


def test_the_ready_heroes_have_the_books_spells():
    assert problems(real_content()) == []


def test_a_cleric_knows_three_cantrips_at_level_1():
    found = problems(with_hero("sister-marigold-sunbeam", cantrips=["sacred-flame"]))
    assert found == ["hero sister-marigold-sunbeam: 1 cantrips, the Cleric table gives 3 at level 1"]


def test_a_wizard_prepares_four_spells_from_its_book_of_six():
    assert "4 at level 1" in problems(with_hero("roman", prepared=["magic-missile"]))[0]
    found = problems(with_hero("roman", book=["magic-missile"], prepared=["magic-missile"] * 4))
    assert any("spellbook of 1 spells, the book gives 6" in p for p in found)
    found = problems(with_hero("roman", prepared=["magic-missile", "ice-knife", "longstrider", "sleep-walk"]))
    assert any("sleep-walk is no spell of content/rules/spells.json" in p for p in found)


def test_a_class_spell_comes_from_the_class_list_and_a_level_with_slots():
    found = problems(with_hero("krug-fernhollow", prepared=["cure-wounds", "magic-missile"]))
    assert found == ["hero krug-fernhollow: magic-missile is not a Ranger spell"]
    found = problems(with_hero("sister-marigold-sunbeam", prepared=["cure-wounds", "healing-word", "bless", "aid"]))
    assert found == ["hero sister-marigold-sunbeam: aid is of level 2, and the hero has no slot of that level"]


def test_magic_initiate_takes_two_cantrips_and_a_level_1_spell_of_the_backgrounds_list():
    feat = {"list": "wizard", "ability": "cha", "cantrips": ["sacred-flame", "light"], "spell": "bless"}
    found = problems(with_hero("nina", initiate=feat))
    assert "hero nina: Magic Initiate is the Cleric list (the Acolyte background)" in found
    feat = {"list": "cleric", "ability": "cha", "cantrips": ["sacred-flame"], "spell": "bless"}
    assert "hero nina: Magic Initiate gives 2 cantrips" in problems(with_hero("nina", initiate=feat))
