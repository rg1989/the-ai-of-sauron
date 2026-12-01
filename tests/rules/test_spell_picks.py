"""The spells a level-up gives by the class tables (game/rules/spell_picks.py): a wizard's two spellbook spells and
its one more prepared spell (from the book, the new ones too), a cleric's fourth cantrip at level 4, Evocation
Savant's two Evocation spells, the slots of the new level, and the always-prepared spells a feature brings."""

import copy

from game.rules import levels, picks, spellbook
from tests.table.real_world import real_content


def sheet(hero: str) -> dict:
    return copy.deepcopy(real_content().heroes[hero])


def pick(found: dict, kind: str) -> dict:
    return next(p for p in found["pending"]["picks"] if p["id"] == kind)


def test_a_wizard_at_level_2_writes_two_spells_into_the_book_and_prepares_one_more():
    roman = sheet("roman")
    found = levels.level_up(roman, real_content())
    book, prepared = pick(found, "book"), pick(found, "prepared")
    assert book["count"] == 2 and "magic-missile" not in {o["id"] for o in book["options"]}
    assert prepared["count"] == 1 and {"sleep", "detect-magic"} <= {o["id"] for o in prepared["options"]}
    assert "Spell slots: 3 of level 1" in found["gains"]
    scholar = {"expertise": ["arcana"]}
    stray = {**scholar, "book": ["burning-hands", "thunderwave"], "prepared": ["shield"]}
    assert picks.answer(roman, real_content(), stray) == "More prepared spells: shield is not one of the choices."
    wrong = {**scholar, "book": ["feather-fall", "thunderwave"], "prepared": ["burning-hands"]}
    assert picks.answer(roman, real_content(), wrong) == "More prepared spells: Burning Hands is not in the spellbook."
    right = {**scholar, "book": ["burning-hands", "thunderwave"], "prepared": ["burning-hands"]}
    assert picks.answer(roman, real_content(), right) is None
    assert roman["spells"]["book"][-2:] == ["burning-hands", "thunderwave"]
    assert "burning-hands" in roman["spells"]["prepared"]
    assert spellbook.slots_max(real_content(), roman) == {1: 3}


def test_a_wizard_at_level_3_also_gets_evocation_savants_two_evocation_spells():
    roman = sheet("roman")
    roman["level"] = 2
    found = levels.level_up(roman, real_content())
    savant = pick(found, "savant")
    schools = {spellbook.spell(real_content(), o["id"])["school"] for o in savant["options"]}
    assert savant["count"] == 2 and schools == {"evocation"}
    assert {"scorching-ray", "shatter"} <= {o["id"] for o in savant["options"]}
    assert spellbook.slots_max(real_content(), roman) == {1: 4, 2: 2}


def test_a_cleric_learns_a_fourth_cantrip_at_level_4_and_options_say_what_is_not_in_play():
    marigold = sheet("sister-marigold-sunbeam")
    marigold["level"] = 3
    found = levels.level_up(marigold, real_content())
    cantrips = pick(found, "cantrips")
    assert cantrips["count"] == 1 and {o["id"] for o in cantrips["options"]} == {"mending", "resistance"}
    assert all(o["text"].endswith("(not in play yet)") for o in cantrips["options"])


def test_a_paladin_at_level_2_always_has_divine_smite_and_casts_it_once_free():
    vex = sheet("vex-brimbuckle")
    levels.level_up(vex, real_content())
    always = {k.id for k in spellbook.known(real_content(), vex) if k.always}
    assert "divine-smite" in always and spellbook.free_max(real_content(), vex, "divine-smite") == 1


def test_a_wood_elf_gets_longstrider_at_level_3_cast_once_free():
    nina = sheet("nina")
    nina["level"] = 3
    assert spellbook.free_max(real_content(), nina, "longstrider") == 1
    assert any(k.id == "longstrider" and k.source == "species" for k in spellbook.known(real_content(), nina))


def test_only_a_wizards_prepared_pick_speaks_of_a_spellbook():
    wizard = pick(levels.level_up(sheet("roman"), real_content()), "prepared")
    cleric = pick(levels.level_up(sheet("sister-marigold-sunbeam"), real_content()), "prepared")
    assert "spellbook" in wizard["text"]
    assert "spellbook" not in cleric["text"]
