"""The spells a level-up gives as picks (docs/heroes.md section 5), by the class tables of the SRD 5.2.1.

    at_level(sheet, content, level) -> [pick]       the spell picks of reaching `level` (the sheet already there):
                                                    more cantrips, more prepared spells, a wizard's two spellbook
                                                    spells
    OPTIONS                                         pick kind -> its options: "cantrips", "book", "savant",
                                                    "prepared"
    cross_check(sheet, content, picks, answers)     a wizard prepares only spells of its book (old or new)
    apply(sheet, kind, given)                       the answer written into the sheet's `spells`

A spell the board does not run yet may be picked (the book allows it): its option's text says "not in play yet".
New spells are of a level the hero has slots for; Evocation Savant's are Wizard Evocation spells of level 2 or lower.
"""

from game.content.model import Content
from game.rules import spellbook


def _top_slot(content: Content, sheet: dict) -> int:
    return max(spellbook.slots_max(content, sheet) or {0: 0})


def _option(content: Content, sid: str) -> dict:
    entry = spellbook.spell(content, sid)
    level = "Cantrip" if entry["level"] == 0 else f"Level {entry['level']}"
    tail = "" if entry.get("play") else " (not in play yet)"
    return {"id": sid, "name": entry["name"], "text": f"{level} {entry['school']}. {entry['text']}{tail}"}


def _of_class(content: Content, sheet: dict, low: int, high: int) -> list[str]:
    klass = sheet.get("class")
    found = spellbook.catalogue(content).items()
    return [sid for sid, e in found if klass in e.get("classes", []) and low <= e["level"] <= high]


def _had(content: Content, sheet: dict) -> set[str]:
    return {k.id for k in spellbook.known(content, sheet)}


def _cantrips(sheet: dict, content: Content, rule: dict) -> list[dict]:
    had = _had(content, sheet)
    return [_option(content, s) for s in _of_class(content, sheet, 0, 0) if s not in had]


def _book(sheet: dict, content: Content, rule: dict) -> list[dict]:
    book = set(spellbook.spells_of(sheet).get("book", []))
    found = _of_class(content, sheet, 1, _top_slot(content, sheet))
    if rule.get("school"):
        found = [s for s in found if spellbook.spell(content, s).get("school") == rule["school"] and _low(content, s)]
    return [_option(content, s) for s in found if s not in book]


def _low(content: Content, sid: str) -> bool:
    return spellbook.spell(content, sid)["level"] <= 2


def _prepared(sheet: dict, content: Content, rule: dict) -> list[dict]:
    own = spellbook.spells_of(sheet)
    taken = set(own.get("prepared", [])) | {k.id for k in spellbook.known(content, sheet) if k.always}
    if "book" in own:
        found = own.get("book", []) + [o["id"] for o in _book(sheet, content, {})]
    else:
        found = _of_class(content, sheet, 1, _top_slot(content, sheet))
    return [_option(content, s) for s in dict.fromkeys(found) if s not in taken]


OPTIONS = {"cantrips": _cantrips, "book": _book, "savant": _book, "prepared": _prepared}
LABELS = {
    "cantrips": ("New cantrips", "You learn more cantrips of your class's list."),
    "book": ("Spells for the spellbook", "Two Wizard spells of a level you have slots for go into your spellbook."),
    "prepared": ("More prepared spells", "You prepare more spells of your class's list."),
}


def _pick(sheet: dict, content: Content, kind: str, count: int) -> dict | None:
    options = OPTIONS[kind](sheet, content, {})
    if count <= 0 or not options:
        return None
    label, text = LABELS[kind]
    if kind == "prepared" and "book" in sheet.get("spells", {}):
        text = "You prepare more spells from your spellbook (the new ones too)."
    return {"id": kind, "label": label, "text": text, "count": min(count, len(options)), "options": options}


def at_level(sheet: dict, content: Content, level: int) -> list[dict]:
    table = spellbook.caster(content, sheet)
    if not table:
        return []
    out = []
    more_cantrips = spellbook.table_at(table, "cantrips", level) - spellbook.table_at(table, "cantrips", level - 1)
    more_prepared = spellbook.table_at(table, "prepared", level) - spellbook.table_at(table, "prepared", level - 1)
    book = int((table.get("book") or {}).get("per_level", 0))
    for kind, count in (("cantrips", more_cantrips), ("book", book), ("prepared", more_prepared)):
        made = _pick(sheet, content, kind, count)
        if made:
            out.append(made)
    return out


def cross_check(sheet: dict, content: Content, picks: list[dict], answers: dict) -> str | None:
    twice = set(map(str, answers.get("savant") or [])) & set(map(str, answers.get("book") or []))
    if twice:
        name = spellbook.spell(content, sorted(twice)[0]).get("name", sorted(twice)[0])
        return f"{name} is both a savant pick and a spellbook pick: choose another for one of them."
    if "book" not in spellbook.spells_of(sheet) or "prepared" not in answers:
        return None
    book = set(spellbook.spells_of(sheet).get("book", []))
    book |= {str(s) for key in ("book", "savant") for s in answers.get(key) or []}
    stray = next((str(s) for s in answers["prepared"] if str(s) not in book), None)
    if stray:
        return f"More prepared spells: {spellbook.spell(content, stray).get('name', stray)} is not in the spellbook."
    return None


def apply(sheet: dict, kind: str, given: list) -> None:
    own = sheet.setdefault("spells", {"cantrips": [], "prepared": []})
    key = {"savant": "book"}.get(kind, kind)
    own[key] = [*own.get(key, []), *[str(g) for g in given]]
