"""The numbers a ready hero's file writes equal the book's derivation (docs/heroes.md section 1).

    problems(content) -> list[str]

The file's `hp`, `ac`, `speed`, `init`, `prof` and `checks` against game/rules/sheet.py with what the hero holds
and wears at Begin (game/rules/sheets.py gear_of_sheet), and each weapon attack the file writes (a spell is the
spells round's) against the attack the hero makes with that weapon: as at Begin, or drawn with both hands free
when it cannot be made at Begin (a longbow behind a scimitar). Without the rules data nothing is checked.
"""

from game.content.model import Content
from game.rules.sheet import numbers
from game.rules.sheets import gear_of_sheet
from game.rules.weapons import THROWN, weapon_attacks
from game.state.model import Held

NUMBERS = (("hp", "max_hp"), ("ac", "ac"), ("speed", "speed"), ("init", "init"), ("prof", "prof"))
ATTACK_KEYS = ("name", "to_hit", "damage", "reach", "range", "kind", "use")


def problems(content: Content) -> list[str]:
    if not content.rules:
        return []
    out = []
    for hero_id in content.act.ready_heroes:
        sheet = content.heroes.get(hero_id)
        if sheet:
            out += hero_problems(content, hero_id, sheet)
    return out


def hero_problems(content: Content, hero_id: str, sheet: dict) -> list[str]:
    holds, wears, pack = gear_of_sheet(sheet)
    found = numbers(sheet, holds, wears, pack, content)
    who = f"hero {hero_id}"
    out = []
    for key, derived in NUMBERS:
        if sheet.get(key) != found[derived]:
            extra = f" ({found['ac_from']})" if key == "ac" else ""
            out.append(f"{who}: {key} is {sheet.get(key)} in the file, the book gives {found[derived]}{extra}")
    written = sheet.get("checks") or {}
    for key, value in found["checks"].items():
        if written.get(key) != value:
            out.append(f"{who}: check {key} is {written.get(key)} in the file, the book gives {value}")
    begin = {a["id"]: a for a in found["attacks"]}
    for entry in sheet.get("attacks") or []:
        if entry.get("kind") != "spell":
            out += _attack_problems(content, sheet, who, entry, begin, found["prof"])
    return out


def _attack_problems(content: Content, sheet: dict, who: str, entry: dict, begin: dict, prof: int) -> list[str]:
    attack_id = str(entry.get("id"))
    derived = begin.get(attack_id) or _free_handed(content, sheet, attack_id, prof)
    if derived is None:
        return [f"{who}: attack {attack_id} is no weapon the hero carries"]
    return [
        f"{who}: attack {attack_id} {key} is {entry.get(key)} in the file, the book gives {derived[key]}"
        for key in ATTACK_KEYS
        if entry.get(key) != derived[key]
    ]


def _free_handed(content: Content, sheet: dict, attack_id: str, prof: int) -> dict | None:
    item_id = attack_id.removesuffix(THROWN)
    if item_id not in content.items:
        return None
    drawn = weapon_attacks(sheet, {}, [Held(item_id), *gear_of_sheet(sheet)[2]], content, prof)  # its arrows too
    return next((a for a in drawn if a["id"] == attack_id), None)
