"""A hero's character sheet in the snapshot (docs/heroes.md section 2): public, every screen shows the same.

    sheet_block(game, content, fig) -> dict | None     None without a sheet or the rules data

The numbers are game/rules/sheet.py's for what the hero holds and wears now; the attacks are its weapon attacks,
then its spells as written, then the Unarmed Strike. `features` are the sheet's class features, species traits and
feats, each with its source, its uses when it has some and `play`: false when the board does not run it yet (the
sheet tags it "not in play yet"). `gear` is the slots (both hands and the body) and the pack, each item with its
card (game/state/item_view.py). `pending` is the level-up's picks not made yet (game/rules/picks.py); `waiting`
the hint when the next level is due and held back by them (game/rules/levels.py waiting; else null);
`spellcasting` is the hero's spells and slots (game/state/spell_view.py; null for a hero with none). `subclass` is
{id, name} from level 3.
"""

from game.content.model import Content
from game.rules import features as feature_rules
from game.rules import levels, spellbook
from game.rules.sheets import numbers_of, sheet_of
from game.rules.weapons import UNARMED
from game.state.item_view import item_view, title
from game.state.model import Figure, Game
from game.state.spell_view import row_notes, spellcasting

SLOT_NAMES = (("right", "Right hand"), ("left", "Left hand"), ("body", "Armour"))


def sheet_block(game: Game, content: Content, fig: Figure) -> dict | None:
    sheet = sheet_of(game, content, fig.id)
    if sheet is None or not content.rules:
        return None
    found = numbers_of(content, sheet, fig)
    klass = content.rules["classes"].get(sheet.get("class"), {})
    background = content.rules["backgrounds"].get(sheet.get("background"), {})
    return {
        "level": int(sheet.get("level", 1)),
        "class": {"id": sheet.get("class"), "name": klass.get("label", title(str(sheet.get("class"))))},
        "subclass": _subclass(content, sheet),
        "species": title(str(sheet.get("race") or sheet.get("species", ""))),
        "background": background.get("label", title(str(sheet.get("background", "")))),
        "prof": found["prof"],
        "abilities": found["abilities"],
        "skills": found["skills"],
        "passive": found["passive"],
        "init": found["init"],
        "speed": found["speed"],
        "ac": found["ac"],
        "ac_from": found["ac_from"],
        "hp": fig.hp,
        "max_hp": fig.max_hp,
        "hit_dice": found["hit_dice"],
        "warnings": found["warnings"],
        "attacks": _attacks(fig, found["attacks"], content, sheet),
        "spellcasting": spellcasting(content, sheet, fig),
        "features": features(content, sheet, found["prof"]),
        "gear": _gear(game, content, fig),
        "pending": sheet.get("pending"),
        "waiting": levels.waiting(game, content, sheet),
    }


def _attacks(fig: Figure, weapons: list[dict], content: Content, sheet: dict) -> list[dict]:
    rows = [_row(a) for a in weapons if a["id"] != UNARMED]
    for spell in (a for a in fig.attacks if a.kind == "spell"):
        entry = spellbook.spell(content, spell.spell) if spell.spell else {}
        rows.append(
            {
                "id": spell.id,
                "name": title(spell.name),
                "to_hit": spell.to_hit,
                "damage": spell.damage,
                "type": entry.get("type", ""),
                "reach": _spell_reach(spell, entry),
                "notes": row_notes(content, sheet, spell) if spell.spell else ("heals" if spell.roll == "heal" else ""),
            }
        )
    return rows + [_row(a) for a in weapons if a["id"] == UNARMED]


def _spell_reach(spell, entry: dict) -> str:
    if entry.get("range") == "self":
        return "self"
    return f"{spell.range} squares" if spell.range else "touch"


def _row(attack: dict) -> dict:
    return {
        "id": attack["id"],
        "name": title(attack["name"]),
        "to_hit": attack["to_hit"],
        "damage": attack["damage"],
        "type": attack["type"],
        "reach": "melee" if attack["kind"] == "melee" else f"{attack['range']} squares",
        "notes": attack["notes"],
    }


def features(content: Content, sheet: dict, prof: int) -> list[dict]:
    known = feature_rules.known(content, sheet)
    out = []
    for fid in [*sheet.get("features", []), *sheet.get("feats", [])]:
        entry, source = known.get(fid, ({}, ""))
        out.append(
            {
                "id": fid,
                "name": entry.get("label", title(fid.replace("-", " "))),
                "source": source,
                "text": entry.get("text", ""),
                "uses": _uses(content, sheet, fid, entry),
                "play": feature_rules.plays(fid, sheet),
            }
        )
    return out


def _uses(content: Content, sheet: dict, fid: str, entry: dict) -> dict | None:
    uses = entry.get("uses")
    if not uses:
        return None
    most = feature_rules.uses_max(content, sheet, fid)
    left = feature_rules.left(content, sheet, fid)
    back = {"left": left, "max": most, "back": "short" if "short" in uses else "long"}
    if isinstance(uses.get("short"), int):
        back["short"] = uses["short"]  # a short rest gives this many back, a long rest all
    return back


def _subclass(content: Content, sheet: dict) -> dict | None:
    sub_id = sheet.get("subclass")
    if not sub_id:
        return None
    sub = feature_rules.klass_of(content, sheet).get("subclass") or {}
    return {"id": sub_id, "name": sub.get("label", title(str(sub_id).replace("-", " ")))}


def _gear(game: Game, content: Content, fig: Figure) -> dict:
    fight = game.fight is not None
    slots = []
    for slot, name in SLOT_NAMES:
        held = fig.wears.get(slot) if slot == "body" else fig.holds.get(slot)
        slots.append({"slot": slot, "name": name, "item": item_view(content, held, fight) if held else None})
    return {"slots": slots, "pack": _counted(content, fig.pack, fight)}


def _counted(content: Content, pack: list, fight: bool) -> list[dict]:
    """One entry a thing and look, with its `count`; several read "Javelin x8" (docs/notes/heroes.md)."""
    entries: dict[tuple, dict] = {}
    for held in pack:
        key = (held.item, held.skin)
        if key not in entries:
            entries[key] = {**item_view(content, held, fight), "count": 0}
        entries[key]["count"] += 1
    for entry in entries.values():
        entry["name"] += f" x{entry['count']}" if entry["count"] > 1 else ""
    return list(entries.values())
