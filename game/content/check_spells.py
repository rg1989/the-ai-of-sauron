"""A ready hero's spells are the book's (SRD 5.2.1; docs/heroes.md section 5), and every spell named is known.

    problems(content) -> list[str]

For a hero of a class with spellcasting (content/rules/classes.json `spellcasting`): as many class cantrips as the
table gives at its level (a Thaumaturge one more), as many prepared spells as the table gives, each of the class's
list (content/rules/spells.json `classes`) and of a level it has slots for, none twice; a wizard's spellbook holds
six spells and two more a level (Evocation Savant two more from level 3) and every prepared spell is in it. The
Magic Initiate feat's spells are two cantrips and one level 1 spell of the list its background names, with
Intelligence, Wisdom or Charisma. A hero of a class without spellcasting has no class spells. Every spell a
feature, a species or a hero names is in the catalogue. A cone or a cube (`shape`: docs/heroes.md section 8) is
of a kind and a whole number of squares, starts at the caster, is aimed at a foe and saved against; a `push` is a
whole number of squares, only on such a spell. Without the catalogue nothing is checked.
"""

from game.content.model import Content
from game.rules import spellbook
from game.rules.armour import order_of
from game.rules.features import klass_of

MINDS = ("int", "wis", "cha")
SAVANT_FROM = 3
SHAPES = ("cone", "cube")


def problems(content: Content) -> list[str]:
    if not spellbook.catalogue(content):
        return []
    out = _named(content) + _shapes(content)
    for hero_id, sheet in sorted(content.heroes.items()):
        out += [f"hero {hero_id}: {p}" for p in hero_problems(content, sheet)]
    return out


def _named(content: Content) -> list[str]:
    """Every spell the rules data names (a feature's always-prepared spells, a species') is in the catalogue."""
    known = spellbook.catalogue(content)
    out = []
    for klass, table in content.rules.get("classes", {}).items():
        entries = [e for level in table.get("levels", {}).values() for e in level]
        entries += [e for level in (table.get("subclass") or {}).get("levels", {}).values() for e in level]
        out += [
            f"class {klass}: {e['id']} names {s}, no spell"
            for e in entries
            for s in e.get("spells", [])
            if s not in known
        ]
    for sid, species in content.rules.get("species", {}).get("species", {}).items():
        sources = list(species.get("traits", []))
        sources += [o for pick in species.get("picks", {}).values() for o in pick.get("options", {}).values()]
        for source in sources:
            for level in (source.get("spells") or {}).values():
                out += [f"species {sid}: {s} is no spell of content/rules/spells.json" for s in level if s not in known]
    return out


def _shapes(content: Content) -> list[str]:
    """A cone or a cube (docs/heroes.md section 8): its kind and size, from the caster at a foe, saved against; a
    push only on such a spell."""
    out = []
    for sid, entry in spellbook.catalogue(content).items():
        out += [f"spell {sid}: {p}" for p in _shape_problems(entry)]
    return out


def _whole(value, least: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= least


def _shape_problems(entry: dict) -> list[str]:
    shape = entry.get("shape")
    out = []
    if shape is not None:
        if not isinstance(shape, dict) or shape.get("kind") not in SHAPES or not _whole(shape.get("size"), 1):
            out.append("a shape is a cone or a cube of 1 square or more")
        if entry.get("range") != "self":
            out.append("a shape starts at the caster (range self)")
        if entry.get("aim") != "foe":
            out.append("a shape is aimed at a foe")
        if entry.get("roll") != "save":
            out.append("a shape is a saving throw spell")
    if "push" in entry and (shape is None or not _whole(entry["push"], 1)):
        out.append("a push is a whole number of squares, of a shape spell")
    return out


def hero_problems(content: Content, sheet: dict) -> list[str]:
    own = sheet.get("spells") or {}
    table = spellbook.caster(content, sheet)
    named = [*own.get("cantrips", []), *own.get("book", []), *own.get("prepared", [])]
    named += [*(own.get("initiate") or {}).get("cantrips", []), (own.get("initiate") or {}).get("spell")]
    unknown = [s for s in named if s and not spellbook.spell(content, s)]
    if unknown:
        return [f"{s} is no spell of content/rules/spells.json" for s in unknown]
    out = _initiate(content, sheet)
    if not table:
        return out + (
            ["a class without spellcasting has no class spells"] if own.get("cantrips") or own.get("prepared") else []
        )
    return out + _counts(content, sheet, table) + _lists(content, sheet) + _book(content, sheet, table)


def _label(content: Content, sheet: dict) -> str:
    return klass_of(content, sheet).get("label", str(sheet.get("class")))


def _counts(content: Content, sheet: dict, table: dict) -> list[str]:
    own, level = sheet.get("spells") or {}, int(sheet.get("level", 1))
    klass = klass_of(content, sheet)
    extra = (
        int((klass.get("orders") or {}).get(order_of(sheet, klass), {}).get("cantrips", 0)) if "orders" in klass else 0
    )
    out = []
    for key in ("cantrips", "prepared"):
        want = spellbook.table_at(table, key, level) + (extra if key == "cantrips" else 0)
        have = own.get(key, [])
        if len(have) != want:
            out.append(f"{len(have)} {key}, the {_label(content, sheet)} table gives {want} at level {level}")
        if len(set(have)) != len(have):
            out.append(f"a {key[:-1]} is listed twice")
    return out


def _lists(content: Content, sheet: dict) -> list[str]:
    own = sheet.get("spells") or {}
    top = max(spellbook.slots_max(content, sheet) or {0: 0})
    out = []
    for sid in [*own.get("cantrips", []), *own.get("book", []), *own.get("prepared", [])]:
        entry = spellbook.spell(content, sid)
        if sheet.get("class") not in entry.get("classes", []):
            out.append(f"{sid} is not a {_label(content, sheet)} spell")
        elif entry["level"] > top:
            out.append(f"{sid} is of level {entry['level']}, and the hero has no slot of that level")
    return list(dict.fromkeys(out))


def _book(content: Content, sheet: dict, table: dict) -> list[str]:
    book = table.get("book")
    own = sheet.get("spells") or {}
    if not book:
        return ["a spellbook, but the class keeps none"] if "book" in own else []
    level = int(sheet.get("level", 1))
    want = int(book["1"]) + int(book.get("per_level", 0)) * (level - 1)
    if "evocation-savant" in sheet.get("features", []) and level >= SAVANT_FROM:
        want += 2
    have = own.get("book", [])
    out = [] if len(have) == want else [f"a spellbook of {len(have)} spells, the book gives {want} at level {level}"]
    out += [f"{s} is prepared but not in the spellbook" for s in own.get("prepared", []) if s not in have]
    return out


def _initiate(content: Content, sheet: dict) -> list[str]:
    feat = (sheet.get("spells") or {}).get("initiate")
    has_feat = "magic-initiate" in sheet.get("feats", [])
    if not feat:
        return ["Magic Initiate: its spells are missing"] if has_feat else []
    background = content.rules.get("backgrounds", {}).get(sheet.get("background"), {})
    want = background.get("list") if background.get("feat") == "magic-initiate" else None
    out = []
    if want and feat.get("list") != want:
        out.append(f"Magic Initiate is the {want.title()} list (the {background.get('label')} background)")
    if feat.get("ability") not in MINDS:
        out.append("Magic Initiate: its ability is Intelligence, Wisdom or Charisma")
    cantrips = feat.get("cantrips", [])
    if len(set(cantrips)) != 2:
        out.append("Magic Initiate gives 2 cantrips")
    on_list = feat.get("list")
    for sid in cantrips:
        if (
            on_list not in spellbook.spell(content, sid).get("classes", [])
            or spellbook.spell(content, sid)["level"] != 0
        ):
            out.append(f"Magic Initiate: {sid} is not a {str(on_list).title()} cantrip")
    entry = spellbook.spell(content, feat.get("spell") or "")
    if entry.get("level") != 1 or on_list not in entry.get("classes", []):
        out.append(f"Magic Initiate: {feat.get('spell')} is not a level 1 {str(on_list).title()} spell")
    return out
