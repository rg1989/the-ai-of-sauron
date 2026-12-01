"""The numbers of an entry of a hero's `attacks` in the snapshot (docs/action-panel.md section 2), so the page never
computes one: `to_hit` (null: no attack roll), `damage` (the dice the sheet shows), `type`, `save` (null, or
{"ability", "dc"}), `math` (the parts the server adds, in the book's order, `[label, number | null]`: a dice part has
null) and `about` (what it does, never empty).

    numbers(game, content, fig, attack, sheet) -> {"to_hit", "damage", "type", "save", "math", "about"}

A weapon: the ability its attack uses (Strength, Dexterity for a ranged weapon, the better for a finesse one), the
proficiency bonus when trained, Archery's +2 for a ranged weapon, Magic Weapon's bonus; its words are its kind, its
properties and its mastery (game/state/weapon_words.py). A spell: its ability and the proficiency bonus (an attack
roll), or the save DC's parts (`math.dc`); its words are the catalogue's `text`. A feature: its dice and its words.
"""

import re

from game.content.model import Content
from game.rules import features, spell_effects, spellbook
from game.rules.armed import weapon_of
from game.rules.sheet import ABILITY_NAMES, mod, prof_of
from game.rules.weapons import UNARMED, trained
from game.state.model import Attack, Figure, Game
from game.state.weapon_words import ability_key, weapon_about

DICE = re.compile(r"^(\d+d\d+)([+-]\d+)?$")


def numbers(game: Game, content: Content, fig: Figure, attack: Attack, sheet: dict) -> dict:
    if attack.spell:
        return _spell(content, attack, sheet)
    if attack.feature:
        return _feature(content, attack, sheet)
    return _weapon(content, fig, attack, sheet)


def split(damage: str, label: str = "Bonus") -> list[list]:
    """ "1d8+3" -> [["1d8", None], [label, 3]]; a flat number is one part; anything else is one dice part."""
    if not damage:
        return []
    if damage.lstrip("-").isdigit():
        return [[label, int(damage)]]
    found = DICE.match(damage.replace(" ", ""))
    if found is None:
        return [[damage, None]]
    parts: list[list] = [[found.group(1), None]]
    if found.group(2):
        parts.append([label, int(found.group(2))])
    return parts


def _math(**parts) -> dict:
    return {key: value for key, value in parts.items() if value}


def _weapon(content: Content, fig: Figure, attack: Attack, sheet: dict) -> dict:
    item = weapon_of(attack, content)
    magic = spell_effects.weapon_bonus(content, fig, attack)
    to_hit = attack.to_hit + magic
    if attack.id == UNARMED and sheet.get("abilities"):
        hit, hurt = _unarmed(sheet)
    elif item is not None and sheet.get("abilities"):
        hit, hurt = _weapon_parts(content, attack, sheet, item)
    else:
        hit, hurt = [["Bonus", attack.to_hit]], split(attack.damage)
    damage = attack.damage
    if magic:
        hit, hurt = hit + [["Magic Weapon", magic]], hurt + [["Magic Weapon", magic]]
        damage = _with(damage, magic)
    return {
        "to_hit": to_hit,
        "damage": damage,
        "type": attack.type or "",
        "save": None,
        "math": _math(to_hit=hit, damage=hurt),
        "about": weapon_about(content, sheet, attack, item),
    }


def _weapon_parts(content: Content, attack: Attack, sheet: dict, item: str) -> tuple[list, list]:
    stats = (content.items.get(item) or {}).get("stats") or {}
    key = ability_key(sheet, stats)
    label, ability = ABILITY_NAMES[key], mod(sheet["abilities"][key])
    hit = [[label, ability]]
    if trained(sheet, content, item):
        hit.append(["Proficiency", prof_of(int(sheet.get("level", 1)))])
    if stats.get("kind") == "ranged" and "archery" in sheet.get("feats", []):
        hit.append(["Archery", 2])
    if sum(n for _, n in hit) != attack.to_hit:  # a hand-made attack: its bonus as it stands
        hit = [["Bonus", attack.to_hit]]
    hurt = split(attack.damage, label)
    if len(hurt) == 2 and hurt[1][1] != ability:
        hurt[1][0] = "Bonus"
    return hit, hurt


def _unarmed(sheet: dict) -> tuple[list, list]:
    strength = mod(sheet["abilities"]["str"])
    prof = prof_of(int(sheet.get("level", 1)))
    return [["Strength", strength], ["Proficiency", prof]], [["Base", 1], ["Strength", strength]]


def _with(damage: str, extra: int) -> str:
    found = DICE.match(damage)
    if found is None:
        return damage
    total = int(found.group(2) or 0) + extra
    return f"{found.group(1)}{total:+d}" if total else found.group(1)


def _spell(content: Content, attack: Attack, sheet: dict) -> dict:
    entry = spellbook.spell(content, attack.spell)
    key = _spell_ability(content, sheet, attack.spell)
    label = ABILITY_NAMES.get(key, "Spellcasting")
    ability = mod(sheet["abilities"][key]) if sheet.get("abilities") and key else 0
    prof = prof_of(int(sheet.get("level", 1)))
    roll = entry.get("roll")
    hit = [[label, ability], ["Proficiency", prof]] if roll == "attack" else []
    save, dc = None, []
    if roll == "save" and entry.get("save") and sheet.get("abilities"):
        save = {"ability": entry["save"], "dc": spellbook.dc(sheet, key)}
        dc = [["Base", 8], ["Proficiency", prof], [label, ability]]
    return {
        "to_hit": attack.to_hit if roll == "attack" else None,
        "damage": attack.damage or "",
        "type": entry.get("type") or "",
        "save": save,
        "math": _math(to_hit=hit, dc=dc, damage=_spell_damage(entry, attack.damage, label)),
        "about": entry.get("text") or attack.name,
    }


def _spell_ability(content: Content, sheet: dict, sid: str) -> str | None:
    if not sheet.get("abilities"):
        return None
    known = next((k for k in spellbook.known(content, sheet) if k.id == sid), None)
    return known.ability if known else spellbook.ability_of(content, sheet)


def _spell_damage(entry: dict, damage: str, label: str) -> list[list]:
    if entry.get("darts"):
        plus = DICE.match(entry.get("dart", ""))
        each = int(plus.group(2) or 0) if plus else 0
        return split(damage, f"{each:+d} a dart")
    return split(damage, label if entry.get("roll") == "heal" else "Bonus")


def _feature(content: Content, attack: Attack, sheet: dict) -> dict:
    entry = features.entry(content, sheet, attack.feature)[0]
    label = "Fighter level" if attack.feature == "second-wind" else "Bonus"
    return {
        "to_hit": None,
        "damage": attack.damage or "",
        "type": "",
        "save": None,
        "math": _math(damage=split(attack.damage, label)),
        "about": entry.get("text") or attack.name,
    }
