"""The 11 ready heroes are frozen level-1 sheets whose numbers follow from their own abilities (SRD 5.2.1)."""

import json
from pathlib import Path

import pytest

HEROES = Path(__file__).resolve().parents[2] / "content" / "heroes"
SKILLS = {
    "athletics": "str", "acrobatics": "dex", "sleight_of_hand": "dex", "stealth": "dex", "arcana": "int",
    "history": "int", "investigation": "int", "nature": "int", "religion": "int", "animal_handling": "wis",
    "insight": "wis", "medicine": "wis", "perception": "wis", "survival": "wis", "deception": "cha",
    "intimidation": "cha", "performance": "cha", "persuasion": "cha",
}  # fmt: skip
ABILITIES = ("str", "dex", "con", "int", "wis", "cha")
SHEETS = sorted(HEROES.glob("*.json"))


def mod(score: int) -> int:
    return (score - 10) // 2


def test_there_are_eleven_ready_heroes_with_roman_and_nina_among_them():
    assert len(SHEETS) == 11
    assert {"roman", "nina"} <= {path.stem for path in SHEETS}


@pytest.mark.parametrize("path", SHEETS, ids=lambda path: path.stem)
def test_every_check_follows_from_the_abilities_the_skills_and_the_saves(path):
    sheet = json.loads(path.read_text())
    abilities, prof = sheet["abilities"], sheet["prof"]
    for skill, ability in SKILLS.items():
        trained = prof * (2 if skill in sheet["expertise"] else 1) if skill in sheet["skills"] else 0
        assert sheet["checks"][skill] == mod(abilities[ability]) + trained, skill
    for ability in ABILITIES:
        assert sheet["checks"][ability] == mod(abilities[ability])
        saved = prof if ability in sheet["saves"] else 0
        assert sheet["checks"][f"{ability} save"] == mod(abilities[ability]) + saved


@pytest.mark.parametrize("path", SHEETS, ids=lambda path: path.stem)
def test_a_sheet_is_level_one_with_room_to_grow(path):
    sheet = json.loads(path.read_text())
    assert sheet["level"] == 1 and sheet["xp"] == 0 and sheet["prof"] == 2
    assert sheet["id"] == path.stem and sheet["voice"] == path.stem
    assert sheet["inventory"] and all("item" in held for held in sheet["inventory"])
    assert sheet["speed"] in (6, 7)  # squares: 30 or 35 feet


@pytest.mark.parametrize("path", SHEETS, ids=lambda path: path.stem)
def test_an_attack_adds_the_ability_and_the_proficiency_bonus(path):
    sheet = json.loads(path.read_text())
    for attack in sheet["attacks"]:
        assert attack["to_hit"] - sheet["prof"] in {mod(score) for score in sheet["abilities"].values()}
        assert attack["kind"] in ("melee", "ranged", "spell") and attack["use"]
        if attack["kind"] == "melee":
            assert attack["reach"] == 1 and attack["range"] == 0
        else:
            assert attack["reach"] == 0 and attack["range"] > 0


def test_roman_holds_his_quarterstaff_in_his_right_hand_and_nina_a_dagger():
    roman = json.loads((HEROES / "roman.json").read_text())
    nina = json.loads((HEROES / "nina.json").read_text())
    assert roman["holds"] == {"right": {"item": "quarterstaff"}}
    assert nina["holds"] == {"right": {"item": "dagger", "skin": "dagger-bard"}}  # the bard's own (docs/weapons.md)
    assert roman["attacks"][0] == {
        "id": "quarterstaff", "name": "quarterstaff", "to_hit": 1, "damage": "1d8-1", "reach": 1, "range": 0,
        "kind": "melee", "use": "staff",
    }  # fmt: skip


def test_the_alert_feat_adds_the_proficiency_bonus_to_initiative():
    tansy = json.loads((HEROES / "tansy-tumbletoe.json").read_text())
    assert "alert" in tansy["feats"] and tansy["init"] == mod(tansy["abilities"]["dex"]) + tansy["prof"]


def test_roman_and_nina_carry_their_spells_and_no_spell_attacks():
    roman = json.loads((HEROES / "roman.json").read_text())
    nina = json.loads((HEROES / "nina.json").read_text())
    assert not [a for a in roman["attacks"] + nina["attacks"] if a.get("kind") == "spell"]
    assert "fire-bolt" in roman["spells"]["cantrips"] and "magic-missile" in roman["spells"]["prepared"]
    assert set(roman["spells"]["prepared"]) <= set(roman["spells"]["book"]) and len(roman["spells"]["book"]) == 6
    assert "healing-word" in nina["spells"]["prepared"] and nina["spells"]["initiate"]["list"] == "cleric"
