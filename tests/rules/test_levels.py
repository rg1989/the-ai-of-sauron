"""Levels by milestone (docs/heroes.md sections 4 and 5): what one level gives by the SRD 5.2.1 class tables, the
picks it waits for, and the answers to them. Real content: the ready heroes' sheets and content/rules/."""

import copy

from game.rules import levels, picks
from game.rules.sheet import hit_dice, max_hp
from tests.table.real_world import real_content, real_game


def sheet(hero: str) -> dict:
    return copy.deepcopy(real_content().heroes[hero])


SPELL_PICKS = ("cantrips", "book", "savant", "prepared")


def with_spells(hero: dict, answers: dict) -> dict:
    """The answers given, and the first options of every spell pick not answered (game/rules/spell_picks.py)."""
    out = dict(answers)
    for pick in hero["pending"]["picks"]:
        if pick["id"] in SPELL_PICKS and pick["id"] not in out:
            out[pick["id"]] = [o["id"] for o in pick["options"][: pick["count"]]]
    return out


def test_the_act_gives_level_2_at_the_pie_thieves_page_3_at_five_pages_and_4_at_the_peak():
    game, content = real_game(), real_content()
    assert levels.milestone(game, content) == 1
    game.pages = ["kobold"]
    assert levels.milestone(game, content) == 2
    game.pages = ["kobold", "mimic", "pseudodragon", "gelatinous-cube", "giant-badger"]
    assert levels.milestone(game, content) == 3
    game.known["snoozeberry-peak"] = ""
    assert levels.milestone(game, content) == 4


def test_a_fighter_at_level_2_gets_its_hit_points_a_hit_die_and_action_surge():
    dottie = sheet("dottie-ironmuffin")
    before = max_hp(dottie, real_content())
    found = levels.level_up(dottie, real_content())
    assert dottie["level"] == 2 and found["level"] == 2
    assert max_hp(dottie, real_content()) == before + 6 + 2 + 1  # d10: 6, Con +2, a dwarf's 1
    assert hit_dice(dottie, real_content()) == {"die": 10, "left": 2, "max": 2}
    assert "action-surge" in dottie["features"] and "tactical-mind" in dottie["features"]
    assert found["gains"][:3] == ["Level 2", "+9 hit points", "One more Hit Die (d10)"]
    assert any(line.startswith("New: Action Surge.") for line in found["gains"])
    assert found["pending"] is None and dottie["pending"] is None


def test_level_3_brings_the_srd_subclass_and_its_features():
    dottie = sheet("dottie-ironmuffin")
    levels.level_up(dottie, real_content())
    found = levels.level_up(dottie, real_content())
    assert dottie["subclass"] == "champion" and "improved-critical" in dottie["features"]
    assert "Subclass: Champion" in found["gains"]


def test_a_bard_at_level_2_waits_for_two_expertise_picks_from_its_trained_skills():
    nina = sheet("nina")
    found = levels.level_up(nina, real_content())
    assert "jack-of-all-trades" in nina["features"]
    pick = found["pending"]["picks"][0]
    assert found["pending"]["level"] == 2 and pick["id"] == "expertise" and pick["count"] == 2
    assert {o["id"] for o in pick["options"]} == set(nina["skills"])
    assert {"id": "religion", "name": "Religion", "text": "Intelligence"} in pick["options"]


def test_the_answers_are_checked_and_then_applied_all_at_once():
    nina = sheet("nina")
    levels.level_up(nina, real_content())
    assert picks.answer(nina, real_content(), {}) == "Choose the Expertise first."
    assert "choose 2 different" in picks.answer(nina, real_content(), {"expertise": ["insight"]})
    assert "is not one of" in picks.answer(nina, real_content(), {"expertise": ["insight", "stealth"]})
    assert "not a choice of this level-up" in picks.answer(nina, real_content(), {"asi": {"cha": 2}})
    assert picks.answer(nina, real_content(), with_spells(nina, {"expertise": ["insight", "performance"]})) is None
    assert nina["expertise"] == ["insight", "performance"] and nina["pending"] is None
    assert picks.answer(nina, real_content(), {"expertise": ["insight", "performance"]}).startswith("No level-up")


def test_level_4_asks_for_the_ability_score_improvement_by_points():
    roman = sheet("roman")
    roman["level"] = 3
    found = levels.level_up(roman, real_content())
    asi = found["pending"]["picks"][0]
    assert asi["id"] == "asi" and asi["points"] == 2
    intel = next(o for o in asi["options"] if o["id"] == "int")
    assert intel == {"id": "int", "name": "Intelligence", "text": "17", "most": 2}
    assert "exactly 2" in picks.answer(roman, real_content(), {"asi": {"int": 1}})
    assert "at most" in picks.answer(roman, real_content(), {"asi": {"int": 3}})
    assert picks.answer(roman, real_content(), with_spells(roman, {"asi": {"int": 1, "con": 1}})) is None
    assert roman["abilities"]["int"] == 18 and roman["abilities"]["con"] == 16


def test_a_score_of_19_may_rise_by_one_only():
    roman = sheet("roman")
    roman["level"], roman["abilities"]["int"] = 3, 19
    asi = levels.level_up(roman, real_content())["pending"]["picks"][0]
    assert next(o for o in asi["options"] if o["id"] == "int")["most"] == 1


def test_a_fighter_at_level_4_picks_one_more_weapon_mastery():
    dottie = sheet("dottie-ironmuffin")
    dottie["level"] = 3
    found = levels.level_up(dottie, real_content())
    ids = [p["id"] for p in found["pending"]["picks"]]
    assert ids == ["asi", "mastery"]
    mastery = found["pending"]["picks"][1]
    assert "greatsword" not in {o["id"] for o in mastery["options"]} and "longsword" in {
        o["id"] for o in mastery["options"]
    }
    assert "Second Wind: three uses." in found["gains"]
    answers = {"asi": {"str": 2}, "mastery": ["longsword"]}
    assert picks.answer(dottie, real_content(), answers) is None
    assert dottie["mastery"] == ["greatsword", "flail", "javelin", "longsword"]


def test_a_paladin_at_level_2_picks_a_fighting_style_it_does_not_have():
    vex = sheet("vex-brimbuckle")
    style = levels.level_up(vex, real_content())["pending"]["picks"][0]
    assert style["id"] == "style" and {o["id"] for o in style["options"]} == {
        "archery", "defense", "great-weapon-fighting", "two-weapon-fighting",
    }  # fmt: skip
    assert picks.answer(vex, real_content(), with_spells(vex, {"style": ["defense"]})) is None
    assert "defense" in vex["feats"]


def test_a_lore_bard_at_level_3_learns_three_skills_it_lacks():
    nina = sheet("nina")
    nina["level"] = 2
    found = levels.level_up(nina, real_content())
    skills = found["pending"]["picks"][0]
    assert nina["subclass"] == "college-of-lore" and skills["id"] == "skills" and skills["count"] == 3
    assert not {o["id"] for o in skills["options"]} & set(nina["skills"])


def test_a_wizard_scholar_takes_expertise_in_a_lore_skill_it_knows():
    roman = sheet("roman")
    pick = levels.level_up(roman, real_content())["pending"]["picks"][0]
    assert {o["id"] for o in pick["options"]} == {"arcana", "history", "investigation", "medicine"}


def test_a_hero_with_picks_waiting_is_not_due_another_level():
    game, content = real_game(), real_content()
    game.pages = ["a", "b", "c", "d", "e"]
    nina = sheet("nina")
    assert levels.due(game, content, nina)
    levels.level_up(nina, content)
    assert not levels.due(game, content, nina)
