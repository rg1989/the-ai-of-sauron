"""Ability checks, skill checks and saving throws of a figure, against a DC.

Ported from the old rules.check, without its fuzzy matching: a stat is a skill ("sleight_of_hand", "Sleight of
Hand"), an ability ("dex", "Dexterity") or a save ("dex save", "Dexterity saving throw"); anything else raises
ValueError, which the DM's reply checker turns into a refusal. The bonus comes from Figure.checks (keys in the same
forms); a skill or save the figure has no entry for falls back to its ability's entry, else 0.
"""

from game.rules.dice import check as d20_check
from game.state.model import Figure

ABILITIES = ("str", "dex", "con", "int", "wis", "cha")
ABILITY_NAMES = {
    "strength": "str",
    "dexterity": "dex",
    "constitution": "con",
    "intelligence": "int",
    "wisdom": "wis",
    "charisma": "cha",
}
SKILLS = {
    "athletics": "str",
    "acrobatics": "dex",
    "sleight_of_hand": "dex",
    "stealth": "dex",
    "arcana": "int",
    "history": "int",
    "investigation": "int",
    "nature": "int",
    "religion": "int",
    "animal_handling": "wis",
    "insight": "wis",
    "medicine": "wis",
    "perception": "wis",
    "survival": "wis",
    "deception": "cha",
    "intimidation": "cha",
    "performance": "cha",
    "persuasion": "cha",
}
SAVE_WORDS = (" saving throw", " save")


def stat_key(stat: str) -> str:
    """The one name of a stat: a skill id, an ability ("dex") or "<ability> save". Raises ValueError."""
    words = " ".join(str(stat).lower().replace("-", " ").replace("_", " ").split())
    save = False
    for suffix in SAVE_WORDS:
        if words.endswith(suffix):
            words, save = words.removesuffix(suffix), True
            break
    words = ABILITY_NAMES.get(words, words)
    if save and words in ABILITIES:
        return f"{words} save"
    if not save and words in ABILITIES:
        return words
    skill = words.replace(" ", "_")
    if not save and skill in SKILLS:
        return skill
    raise ValueError(f"unknown skill or ability: {stat!r}")


def ability_of(key: str) -> str:
    if key in SKILLS:
        return SKILLS[key]
    return key.removesuffix(" save")


def bonus_of(figure: Figure, key: str) -> int:
    """The figure's bonus for a stat key: its own entry, else its ability's, else 0."""
    known = {stat_key(k): int(v) for k, v in figure.checks.items()}
    if key in known:
        return known[key]
    return known.get(ability_of(key), 0)


def check(figure: Figure, stat: str, dc: int, rng=None, adv: bool = False, dis: bool = False, lucky=False) -> dict:
    """Roll the figure's check or save (`lucky`: a halfling's Luck rerolls a 1). Returns the dice.check fields plus
    {"who", "stat", "kind"}."""
    key = stat_key(stat)
    out = d20_check(bonus_of(figure, key), dc, rng, adv, dis, lucky)
    out.update({"who": figure.id, "stat": key, "kind": "save" if key.endswith(" save") else "check"})
    return out
