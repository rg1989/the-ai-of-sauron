"""A hero's spells on its character sheet (docs/heroes.md section 2 `spellcasting`), from game/rules/spellbook.py.

    spellcasting(content, sheet, fig) -> dict | None     None for a hero with no spell at all
    spell_view(content, sheet, known) -> dict            one spell as the sheet shows it
    row_notes(content, sheet, attack) -> str             the words of a spell's row among the sheet's attacks

`cantrips` are every cantrip the hero knows (its class's, its feat's, its species'); `prepared` its prepared spells
and those always prepared; `known` what it could prepare and has not (a wizard's spellbook; another class's list
of the levels it has slots for); `can_prepare` the class table's count (always-prepared spells do not count);
`changes`: "long" (any after a Long Rest), "one" (one after a Long Rest) or "level" (one at a level-up).
"""

from game.content.model import Content
from game.rules import spellbook
from game.rules.sheet import ABILITY_NAMES
from game.state.model import Attack, Figure


def _range(entry: dict) -> str:
    reach = entry.get("range")
    if reach in ("touch", "self"):
        return reach
    return f"{reach} squares"


def spell_view(content: Content, sheet: dict, known: spellbook.Known) -> dict:
    entry = spellbook.spell(content, known.id)
    most = spellbook.free_max(content, sheet, known.id)
    free = {"left": spellbook.free_left(content, sheet, known.id), "max": most} if most else None
    return {
        "id": known.id,
        "name": entry.get("name", known.id),
        "level": int(entry.get("level", 0)),
        "school": entry.get("school", ""),
        "cost": entry.get("cost", "action"),
        "range": _range(entry),
        "roll": entry.get("roll", "auto"),
        "text": entry.get("text", ""),
        "play": bool(entry.get("play")),
        "concentration": bool(entry.get("concentration")),
        "always": known.always,
        "source": known.source,
        "ability": known.ability,
        "free": free,
    }


def _could(content: Content, sheet: dict, taken: set[str]) -> list[str]:
    own = spellbook.spells_of(sheet)
    if "book" in own:
        return [s for s in own["book"] if s not in taken]
    top = max(spellbook.slots_max(content, sheet) or {0: 0})
    klass = sheet.get("class")
    found = spellbook.catalogue(content).items()
    return [sid for sid, e in found if klass in e.get("classes", []) and 1 <= e["level"] <= top and sid not in taken]


def spellcasting(content: Content, sheet: dict, fig: Figure) -> dict | None:
    known = spellbook.known(content, sheet)
    table = spellbook.caster(content, sheet)
    if not known and not table:
        return None
    ability = spellbook.ability_of(content, sheet) or (known[0].ability if known else "int")
    slots = spellbook.slots_max(content, sheet)
    left = spellbook.slots_left(content, sheet)
    levelled = [k for k in known if spellbook.spell(content, k.id).get("level", 0) > 0]
    taken = {k.id for k in levelled}
    unknown = [spellbook.Known(sid, "class", ability) for sid in _could(content, sheet, taken)]
    return {
        "ability": ability,
        "ability_name": ABILITY_NAMES[ability],
        "dc": spellbook.dc(sheet, ability),
        "attack": spellbook.attack_bonus(sheet, ability),
        "slots": [{"level": lv, "max": n, "left": left.get(lv, 0)} for lv, n in sorted(slots.items())],
        "cantrips": [spell_view(content, sheet, k) for k in known if k not in levelled],
        "prepared": [spell_view(content, sheet, k) for k in levelled],
        "known": [spell_view(content, sheet, k) for k in unknown],
        "can_prepare": spellbook.table_at(table, "prepared", int(sheet.get("level", 1))) if table else 0,
        "changes": table.get("changes") if table else None,
        "concentrating": fig.concentrating or None,
    }


def row_notes(content: Content, sheet: dict, attack: Attack) -> str:
    entry = spellbook.spell(content, attack.spell)
    words = []
    if entry.get("save"):
        known = next((k for k in spellbook.known(content, sheet) if k.id == attack.spell), None)
        dc = spellbook.dc(sheet, known.ability) if known else 0
        words.append(f"{ABILITY_NAMES[entry['save']]} save, DC {dc}")
    if entry.get("roll") == "heal":
        words.append("heals")
    if entry.get("cost") == "bonus":
        words.append("bonus action")
    if entry.get("concentration"):
        words.append("concentration")
    if entry.get("area"):
        words.append(f"{int(entry['area']) * 5}-ft sphere")
    if entry.get("shape"):
        words.append(f"{int(entry['shape']['size']) * 5}-ft {entry['shape']['kind']}")
    return " · ".join(words)
