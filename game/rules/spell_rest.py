"""What rests do to spells (SRD 5.2.1), and the prepared spells changed during a long rest.

on_rest(game, content, kind) -> {hero id: [words]}   a rest begins: lasting spells whose time is up end; a
                                                   long rest gives back every slot and every cast with no slot
                                                   and keeps the prepared list it may change; a short rest
                                                   runs a wizard's Arcane Recovery
arcane_recovery(content, sheet) -> [levels]        spent slots back, their levels adding up to half the wizard
                                                   level (rounded up) at most, the highest first; once a long
                                                   rest (the board takes it for the player, as it spends a
                                                   Bardic Inspiration die)
prepare(game, content, fig, spells) -> str | None  during a long rest: the hero's new prepared list, the class
                                                   table's count, from its spellbook (a wizard) or its class's
                                                   list of the levels it has slots for; a paladin or a ranger
                                                   changes one spell a long rest; a bard changes none (it swaps
                                                   one at a level-up)
"""

from game.content.model import Content
from game.rules import features, spell_effects, spellbook
from game.state.model import Figure, Game

TOP_RECOVERED = 5  # no slot of level 6 or higher


def on_rest(game: Game, content: Content, kind: str) -> dict[str, list[str]]:
    spell_effects.expire(game, content, kind)
    said = {}
    for fig in game.heroes():
        sheet = features.own(game, content, fig.id)
        if not sheet:
            continue
        if kind == "long":
            spellbook.long_rest(sheet)
            sheet.setdefault("spent", {})["rested"] = list(spellbook.spells_of(sheet).get("prepared", []))
        elif features.has(sheet, "arcane-recovery"):
            back = arcane_recovery(content, sheet)
            if back:
                said[fig.id] = [f"Arcane Recovery: a level {lv} slot back" for lv in back]
    return said


def arcane_recovery(content: Content, sheet: dict) -> list[int]:
    if features.left(content, sheet, "arcane-recovery") == 0:
        return []
    budget = (int(sheet.get("level", 1)) + 1) // 2
    spent = (sheet.get("spent") or {}).get("slots") or {}
    back = []
    for level in sorted((int(k) for k in spent), reverse=True):
        while int(spent.get(str(level), 0)) > 0 and level <= min(budget, TOP_RECOVERED):
            spellbook.give_slot(sheet, level)
            budget -= level
            back.append(level)
    if back:
        features.spend(sheet, "arcane-recovery")
    return back


def _options(content: Content, sheet: dict) -> set[str]:
    own = spellbook.spells_of(sheet)
    if "book" in own:
        return set(own["book"])
    top = max(spellbook.slots_max(content, sheet) or {0: 0})
    klass = sheet.get("class")
    found = spellbook.catalogue(content).items()
    return {sid for sid, e in found if klass in e.get("classes", []) and 1 <= e["level"] <= top}


def prepare(game: Game, content: Content, fig: Figure, spells) -> str | None:
    if game.rest != "long":
        return "Prepared spells change during a long rest."
    sheet = features.own(game, content, fig.id)
    table = spellbook.caster(content, sheet)
    if not table:
        return f"{fig.name} prepares no spells."
    if table.get("changes") == "level":
        return f"{fig.name} changes a prepared spell only when gaining a level."
    if not isinstance(spells, list) or len(set(map(str, spells))) != len(spells):
        return "Choose each prepared spell once."
    spells = [str(s) for s in spells]
    why = _fits(content, sheet, fig, table, spells)
    if why:
        return why
    sheet.setdefault("spells", {})["prepared"] = spells
    return None


def _fits(content: Content, sheet: dict, fig: Figure, table: dict, spells: list[str]) -> str | None:
    want = spellbook.table_at(table, "prepared", int(sheet.get("level", 1)))
    if len(spells) != want:
        return f"{fig.name} prepares {want} spells."
    always = {k.id for k in spellbook.known(content, sheet) if k.always}
    allowed = _options(content, sheet)
    for sid in spells:
        name = spellbook.spell(content, sid).get("name", sid)
        if sid in always:
            return f"{name} is always prepared: it does not take a place."
        if sid not in allowed:
            where = "in the spellbook" if "book" in spellbook.spells_of(sheet) else "a spell the hero can prepare"
            return f"{name} is not {where}."
    before = (sheet.get("spent") or {}).get("rested") or spellbook.spells_of(sheet).get("prepared", [])
    if table.get("changes") == "one" and len([s for s in spells if s not in before]) > 1:
        return f"{fig.name} changes one prepared spell a long rest."
    return None
