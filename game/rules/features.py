"""A hero's class features, species traits and feats: what each one is, its uses, and whether the board runs it.

    own(game, content, hero_id) -> dict                 the hero's sheet in the game, to be changed
    entry(content, sheet, fid) -> (entry, source)      the rules data of a feature the hero has ({}, "" if unknown)
    known(content, sheet) -> {fid: (entry, source)}     every feature the class (to the hero's level), its subclass,
                                                        its species and the feats know
    has(sheet, fid) -> bool                              the hero has it (a feature, a trait or a feat)
    at_level(value, level)                               a value that grows: {"1": "1d6", "3": "2d6"} -> by level
    uses_max(content, sheet, fid) -> int | None          its uses (None: it has none)
    left(content, sheet, fid) -> int | None              the uses not spent
    spend(sheet, fid, n=1)                               count n uses spent (sheet["spent"]["features"])
    back(content, sheet, kind)                           a rest gives uses back: "short" or "long" (SRD 5.2.1)
    plays(fid, sheet) -> bool                            the board runs it now (false: "not in play yet")

Uses come from the entry's `uses`: {"n": 2 | "pb" | "cha" | {"per_level": 5} | {"1": 2, "4": 3}, "long": "all",
"short": 1 | "all"}. Lay on Hands counts hit points, not uses. What is spent lives in the sheet (docs/heroes.md 1).
"""

import copy

from game.content.model import Content
from game.rules.sheet import mod, prof_of

# What the board runs now (docs/heroes.md section 5): the features whose whole effect is in the derived numbers,
# and those coded at roll time or used from the turn bar, and the spells round's (game/rules/spellbook.py,
# casting.py). The rest are "not in play yet".
IN_PLAY = frozenset(
    (
        "expertise keen-senses skillful skilled versatile dwarven-toughness unarmored-defense alert defense archery "
        "divine-order second-wind action-surge improved-critical sneak-attack cunning-action steady-aim "
        "bardic-inspiration jack-of-all-trades lay-on-hands colossus-slayer savage-attacker great-weapon-fighting "
        "two-weapon-fighting weapon-mastery luck relentless-endurance gnomish-cunning scholar deft-explorer "
        "bonus-proficiencies ability-score-improvement "
        "spellcasting arcane-recovery potent-cantrip evocation-savant disciple-of-life life-domain-spells "
        "paladins-smite oath-of-devotion-spells favored-enemy magic-initiate elven-lineage gnomish-lineage "
        "otherworldly-presence"
    ).split()
)
STYLES = frozenset({"archery", "defense", "great-weapon-fighting", "two-weapon-fighting"})


def own(game, content: Content, hero_id: str) -> dict:
    """The hero's sheet in the game, to be changed (a copy of the content's for a game made before sheets; {} for
    a figure that has none). The content's own sheet is never changed."""
    if hero_id not in game.sheets and hero_id in content.heroes:
        game.sheets[hero_id] = copy.deepcopy(content.heroes[hero_id])
    return game.sheets.get(hero_id, {})


def classes(content: Content) -> dict:
    return content.rules.get("classes", {})


def klass_of(content: Content, sheet: dict) -> dict:
    return classes(content).get(sheet.get("class"), {})


def has(sheet: dict, fid: str) -> bool:
    return fid in sheet.get("features", []) or fid in sheet.get("feats", [])


def known(content: Content, sheet: dict) -> dict:
    rules = content.rules
    klass = klass_of(content, sheet)
    found = {}
    for level, entries in klass.get("levels", {}).items():
        for item in entries:
            if not item.get("grow"):
                found.setdefault(item["id"], (item, f"{klass.get('label', '')} {level}"))
    sub = klass.get("subclass") or {}
    for level, entries in sub.get("levels", {}).items():
        for item in entries:
            found.setdefault(item["id"], (item, f"{sub.get('label', '')} {level}"))
    species = rules.get("species", {}).get("species", {}).get(sheet.get("species"), {})
    for trait in species.get("traits", []):
        found.setdefault(trait["id"], (trait, species.get("label", "")))
    for fid, feat in rules.get("feats", {}).items():
        source = "Origin feat" if feat.get("kind") == "origin" else "Fighting Style"
        found.setdefault(fid, ({**feat, "id": fid}, source))
    return found


def entry(content: Content, sheet: dict, fid: str) -> tuple[dict, str]:
    return known(content, sheet).get(fid, ({}, ""))


def at_level(value, level: int):
    """A value by the hero's level: {"1": 2, "4": 3} gives 2 at levels 1 to 3 and 3 from level 4."""
    if not isinstance(value, dict) or not value or not all(str(k).isdigit() for k in value):
        return value
    steps = sorted((int(k), v) for k, v in value.items())
    found = steps[0][1]
    for step, v in steps:
        if step <= level:
            found = v
    return found


def amount(value, sheet: dict) -> int:
    """A number of uses: a number, "pb" (the proficiency bonus), "cha" (the Charisma modifier, 1 at least),
    {"per_level": 5} or a value by level."""
    level = int(sheet.get("level", 1))
    value = at_level(value, level)
    if value == "pb":
        return prof_of(level)
    if value == "cha":
        return max(1, mod(sheet["abilities"]["cha"]))
    if isinstance(value, dict):
        return int(value.get("per_level", 0)) * level
    return int(value)


def uses_max(content: Content, sheet: dict, fid: str) -> int | None:
    uses = entry(content, sheet, fid)[0].get("uses")
    if not uses:
        return None
    return amount(uses.get("n", 1), sheet)


def _spent(sheet: dict) -> dict:
    return sheet.setdefault("spent", {}).setdefault("features", {})


def spent_of(sheet: dict, fid: str) -> int:
    return int(((sheet.get("spent") or {}).get("features") or {}).get(fid, 0))


def left(content: Content, sheet: dict, fid: str) -> int | None:
    most = uses_max(content, sheet, fid)
    if most is None:
        return None
    return max(0, most - spent_of(sheet, fid))


def spend(sheet: dict, fid: str, n: int = 1) -> None:
    spent = _spent(sheet)
    spent[fid] = int(spent.get(fid, 0)) + int(n)


def back(content: Content, sheet: dict, kind: str) -> list[str]:
    """A rest gives uses back by each feature's rule: a long rest all; a short rest what `short` says (a number
    of uses, or all). Returns the ids that got any back."""
    spent = _spent(sheet)
    out = []
    for fid, n in list(spent.items()):
        uses = entry(content, sheet, fid)[0].get("uses") or {}
        rule = uses.get("long", "all") if kind == "long" else uses.get("short")
        if not n or rule is None:
            continue
        spent[fid] = 0 if rule == "all" else max(0, int(n) - int(rule))
        out.append(fid)
    return out


def plays(fid: str, sheet: dict) -> bool:
    if fid == "fighting-style":
        return bool(STYLES & set(sheet.get("feats", [])))
    return fid in IN_PLAY
