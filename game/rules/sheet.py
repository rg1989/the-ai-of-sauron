"""Every number of a hero, derived from its sheet and what it holds and wears, by the SRD 5.2.1 (docs/heroes.md 1).

    numbers(sheet, holds, wears, pack, content) -> dict
        prof, abilities [{id, name, score, mod, save, trained}], skills [{id, name, ability, bonus, trained}],
        checks (the Figure.checks keys: skills, abilities, "<ability> save"), passive, init, speed (squares), ac,
        ac_from, max_hp, hit_dice {die, left, max}, warnings, attacks (game/rules/weapons.py)

The sheet is the character (content/heroes/<id>.json, then Game.sheets): its `abilities` are the final scores,
`saves`, `skills` and `expertise` its training, `feats` and `features` what it has, `picks` its choices (a species'
lineage, a cleric's order: the class's and species' defaults when it has none), `spent` what is used. Speed is the
species' (a wood elf's 35 ft), in 5 ft squares. Hit points: the Hit Die and Constitution at level 1, then the fixed
value (half the die plus one) and Constitution for each level after, plus a dwarf's 1 a level.
"""

from game.content.model import Content
from game.rules import armour, flasks, weapons
from game.rules.checks import ABILITIES, SKILLS

ABILITY_NAMES = {
    "str": "Strength",
    "dex": "Dexterity",
    "con": "Constitution",
    "int": "Intelligence",
    "wis": "Wisdom",
    "cha": "Charisma",
}
SKILL_NAMES = {"sleight_of_hand": "Sleight of Hand", "animal_handling": "Animal Handling"}
LORE = ("arcana", "religion")  # a Thaumaturge adds Wisdom to these
SQUARE = 5  # feet


def mod(score) -> int:
    return (int(score) - 10) // 2


def prof_of(level: int) -> int:
    return 2 + (max(1, int(level)) - 1) // 4


def numbers(sheet: dict, holds: dict, wears: dict, pack: list, content: Content) -> dict:
    level = int(sheet.get("level", 1))
    prof = prof_of(level)
    abilities = _abilities(sheet, prof)
    skills = _skills(sheet, prof, content)
    checks = _checks(abilities, skills)
    ac, ac_from = armour.armour_class(sheet, holds, wears, content)
    return {
        "prof": prof,
        "abilities": abilities,
        "skills": skills,
        "checks": checks,
        "passive": 10 + checks["perception"],
        "init": _init(sheet, prof),
        "speed": _speed(sheet, content) - armour.speed_penalty(sheet, wears, content),
        "ac": ac,
        "ac_from": ac_from,
        "max_hp": max_hp(sheet, content),
        "hit_dice": hit_dice(sheet, content),
        "warnings": armour.warnings(sheet, holds, wears, content),
        "attacks": weapons.weapon_attacks(sheet, holds, pack, content, prof)
        + flasks.flask_attacks(sheet, holds, pack, content, prof),
    }


def _abilities(sheet: dict, prof: int) -> list[dict]:
    out = []
    for ability in ABILITIES:
        score = int(sheet["abilities"][ability])
        trained = ability in sheet.get("saves", [])
        out.append(
            {
                "id": ability,
                "name": ABILITY_NAMES[ability],
                "score": score,
                "mod": mod(score),
                "save": mod(score) + (prof if trained else 0),
                "trained": trained,
            }
        )
    return out


def _skills(sheet: dict, prof: int, content: Content) -> list[dict]:
    jack = "jack-of-all-trades" in sheet.get("features", [])
    out = []
    for skill, ability in SKILLS.items():
        trained = _training(sheet, skill)
        bonus = mod(sheet["abilities"][ability])
        bonus += {"yes": prof, "expertise": 2 * prof}.get(trained, prof // 2 if jack else 0)
        if skill in LORE and _thaumaturge(sheet, content):
            bonus += max(1, mod(sheet["abilities"]["wis"]))
        out.append({"id": skill, "name": skill_name(skill), "ability": ability, "bonus": bonus, "trained": trained})
    return out


def skill_name(skill: str) -> str:
    return SKILL_NAMES.get(skill, skill.replace("_", " ").title())


def _training(sheet: dict, skill: str) -> str:
    if skill in sheet.get("expertise", []):
        return "expertise"
    return "yes" if skill in sheet.get("skills", []) else "no"


def _thaumaturge(sheet: dict, content: Content) -> bool:
    klass = content.rules.get("classes", {}).get(sheet.get("class"), {})
    if "orders" not in klass:
        return False
    return armour.order_of(sheet, klass) == "thaumaturge"


def _checks(abilities: list[dict], skills: list[dict]) -> dict[str, int]:
    checks = {s["id"]: s["bonus"] for s in skills}
    for a in abilities:
        checks[a["id"]] = a["mod"]
        checks[f"{a['id']} save"] = a["save"]
    return checks


def _init(sheet: dict, prof: int) -> int:
    return mod(sheet["abilities"]["dex"]) + (prof if "alert" in sheet.get("feats", []) else 0)


def species_of(sheet: dict, content: Content) -> dict:
    return content.rules.get("species", {}).get("species", {}).get(sheet.get("species"), {})


def _speed(sheet: dict, content: Content) -> int:
    """The species' walking speed with its chosen lineage (a wood elf's 35 ft), in squares."""
    species = species_of(sheet, content)
    feet = int(species.get("speed", 30))
    picks = sheet.get("picks") or {}
    for key, pick in species.get("picks", {}).items():
        option = pick.get("options", {}).get(picks.get(key, pick.get("default")), {})
        feet = int(option.get("speed", feet))
    return feet // SQUARE


def hit_die(sheet: dict, content: Content) -> int:
    return int(content.rules.get("classes", {}).get(sheet.get("class"), {}).get("hd", 8))


def max_hp(sheet: dict, content: Content) -> int:
    level = int(sheet.get("level", 1))
    die, con = hit_die(sheet, content), mod(sheet["abilities"]["con"])
    per_level = int(species_of(sheet, content).get("hp_per_level", 0))
    return die + con + (level - 1) * (die // 2 + 1 + con) + per_level * level


def hit_dice(sheet: dict, content: Content) -> dict:
    level = int(sheet.get("level", 1))
    spent = int((sheet.get("spent") or {}).get("hit_dice", 0))
    return {"die": hit_die(sheet, content), "left": max(0, level - spent), "max": level}
