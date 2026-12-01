"""A hero's spells by the SRD 5.2.1: what it knows and can cast, its slots and its casts with no slot.

    spell(content, sid) -> dict                      the catalogue entry (content/rules/spells.json), {} if unknown
    caster(content, sheet) -> dict                   the class's spellcasting table ({} for a class without one)
    table_at(table, key, level) -> int               a number of the table at a level (cantrips, prepared)
    slots_max(content, sheet) -> {level: n}          the class table's slots at the hero's level
    slots_left(content, sheet) -> {level: n}
    spend_slot(sheet, level) / give_slot(sheet, level)
    known(content, sheet) -> [Known]                 every spell the hero has now: its cantrips, prepared spells,
                                                     the spells a feature, its feat or its species gives
    free_max(content, sheet, sid) / free_left(...) / spend_free(sheet, sid)   casts with no slot (a Long Rest)
    ability_of(content, sheet) -> str | None         the class's spellcasting ability
    dc(sheet, ability) / attack_bonus(sheet, ability)

The sheet's `spells` is {"cantrips", "book" (a wizard's spellbook), "prepared", "initiate": {"list", "ability",
"cantrips", "spell"}} (the Magic Initiate feat's). What is spent lives in `spent`: {"slots": {"1": n}, "free":
{spell id: n}}. A species' spells use the class's spellcasting ability, else the best of Int, Wis and Cha.
"""

from dataclasses import dataclass

from game.content.model import Content
from game.rules import features
from game.rules.sheet import mod, prof_of, species_of

MINDS = ("int", "wis", "cha")


@dataclass(frozen=True)
class Known:
    id: str
    source: str  # class | feature | initiate | species
    ability: str
    always: bool = False  # always prepared: it does not count against the prepared spells


def catalogue(content: Content) -> dict:
    return content.rules.get("spells", {}).get("spells", {})


def spell(content: Content, sid: str) -> dict:
    return catalogue(content).get(sid, {})


def caster(content: Content, sheet: dict) -> dict:
    return features.klass_of(content, sheet).get("spellcasting") or {}


def table_at(table: dict, key: str, level: int) -> int:
    return int(features.at_level(table.get(key) or {"1": 0}, level) or 0)


def level_of(sheet: dict) -> int:
    return int(sheet.get("level", 1))


def spells_of(sheet: dict) -> dict:
    return sheet.get("spells") or {}


def slots_max(content: Content, sheet: dict) -> dict[int, int]:
    rows = caster(content, sheet).get("slots") or {}
    row = features.at_level(rows, level_of(sheet)) if rows else {}
    return {int(k): int(v) for k, v in (row or {}).items()}


def _spent(sheet: dict, key: str) -> dict:
    return sheet.setdefault("spent", {}).setdefault(key, {})


def slots_left(content: Content, sheet: dict) -> dict[int, int]:
    spent = (sheet.get("spent") or {}).get("slots") or {}
    return {lv: max(0, n - int(spent.get(str(lv), 0))) for lv, n in slots_max(content, sheet).items()}


def spend_slot(sheet: dict, level: int) -> None:
    spent = _spent(sheet, "slots")
    spent[str(level)] = int(spent.get(str(level), 0)) + 1


def give_slot(sheet: dict, level: int) -> None:
    spent = _spent(sheet, "slots")
    spent[str(level)] = max(0, int(spent.get(str(level), 0)) - 1)


def ability_of(content: Content, sheet: dict) -> str | None:
    return caster(content, sheet).get("ability")


def _best_mind(sheet: dict) -> str:
    return max(MINDS, key=lambda a: (int(sheet["abilities"][a]), -MINDS.index(a)))


def dc(sheet: dict, ability: str) -> int:
    return 8 + prof_of(level_of(sheet)) + mod(sheet["abilities"][ability])


def attack_bonus(sheet: dict, ability: str) -> int:
    return prof_of(level_of(sheet)) + mod(sheet["abilities"][ability])


def known(content: Content, sheet: dict) -> list[Known]:
    """Every spell the hero has, once each: an always-prepared one wins over the same spell prepared."""
    found: dict[str, Known] = {}
    for entry in [*_always(content, sheet), *_initiate(sheet), *_species(content, sheet), *_class(content, sheet)]:
        if entry.id not in found or (entry.always and not found[entry.id].always):
            found[entry.id] = entry
    order = {sid: n for n, sid in enumerate(catalogue(content))}
    return sorted(found.values(), key=lambda k: (spell(content, k.id).get("level", 0), order.get(k.id, 999)))


def _class(content: Content, sheet: dict) -> list[Known]:
    ability = ability_of(content, sheet)
    if ability is None:
        return []
    own = spells_of(sheet)
    return [Known(sid, "class", ability) for sid in [*own.get("cantrips", []), *own.get("prepared", [])]]


def _always(content: Content, sheet: dict) -> list[Known]:
    ability = ability_of(content, sheet) or _best_mind(sheet)
    out = []
    for fid in sheet.get("features", []):
        given = features.entry(content, sheet, fid)[0].get("spells", [])
        if not isinstance(given, list):
            continue  # a species trait's spells by level are _species'
        out += [Known(sid, "feature", ability, always=True) for sid in given]
    return out


def _initiate(sheet: dict) -> list[Known]:
    feat = spells_of(sheet).get("initiate")
    if not feat:
        return []
    ability = feat.get("ability") or _best_mind(sheet)
    out = [Known(sid, "initiate", ability) for sid in feat.get("cantrips", [])]
    if feat.get("spell"):
        out.append(Known(feat["spell"], "initiate", ability, always=True))
    return out


def species_spells(content: Content, sheet: dict) -> tuple[list[str], dict]:
    """The species' spells at the hero's level and its casts with no slot ({spell id: n or "pb"})."""
    species = species_of(sheet, content)
    picks = sheet.get("picks") or {}
    sources = [t for t in species.get("traits", []) if t["id"] in sheet.get("features", [])]
    for key, pick in species.get("picks", {}).items():
        sources.append(pick.get("options", {}).get(picks.get(key, pick.get("default")), {}))
    spells, free = [], {}
    for source in sources:
        for level, sids in (source.get("spells") or {}).items():
            if int(level) <= level_of(sheet):
                spells += [s for s in sids if s not in spells]
        free.update(source.get("free") or {})
    return spells, free


def _species(content: Content, sheet: dict) -> list[Known]:
    spells, _ = species_spells(content, sheet)
    ability = ability_of(content, sheet) or _best_mind(sheet)
    return [Known(sid, "species", ability, always=True) for sid in spells]


def free_max(content: Content, sheet: dict, sid: str) -> int:
    """The casts of a spell with no slot a Long Rest gives: Paladin's Smite, Favored Enemy, the Magic Initiate
    spell, a species' spell of level 1 or more (once, or as its trait says)."""
    if spell(content, sid).get("level", 0) == 0:
        return 0
    total = 0
    for fid in sheet.get("features", []):
        free = features.entry(content, sheet, fid)[0].get("free") or {}
        if sid in free:
            total += features.amount(free[sid], sheet)
    if (spells_of(sheet).get("initiate") or {}).get("spell") == sid:
        total += 1
    spells, free = species_spells(content, sheet)
    if sid in spells:
        total += features.amount(free.get(sid, 1), sheet)
    return total


def free_left(content: Content, sheet: dict, sid: str) -> int:
    spent = int(((sheet.get("spent") or {}).get("free") or {}).get(sid, 0))
    return max(0, free_max(content, sheet, sid) - spent)


def spend_free(sheet: dict, sid: str) -> None:
    spent = _spent(sheet, "free")
    spent[sid] = int(spent.get(sid, 0)) + 1


def long_rest(sheet: dict) -> None:
    """A Long Rest gives back every slot and every cast with no slot."""
    spent = sheet.setdefault("spent", {})
    spent["slots"] = {}
    spent["free"] = {}
