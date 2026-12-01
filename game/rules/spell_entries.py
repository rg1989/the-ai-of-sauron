"""The spells a hero casts from the turn bar, as attack entries (docs/heroes.md section 2).

    entries(content, sheet) -> [attack dict]    every spell the hero has that the board runs (`play` in the
                                               catalogue): its cantrips, prepared spells and always-prepared ones
    aim_of(entry) -> "foe" | "friend" | "self"
    shown_damage(content, sheet, known) -> str  the dice the sheet shows ("1d10", "3d4+3", "2d8+3")
    reach_of(entry) -> (reach, range)           touch: 1 square; self: 0; else the range in squares

An entry's id is the spell's id, `kind` "spell", `use` "spell", `spell` and `level` the spell's; `to_hit` is the
spell attack bonus of the spell's ability (its class's, its feat's or its species'), `bonus` when it is cast as a
bonus action.
"""

from game.content.model import Content
from game.rules import spellbook
from game.rules.sheet import mod


def aim_of(entry: dict) -> str:
    if entry.get("aim"):
        return entry["aim"]
    if entry.get("range") == "self":
        return "self"
    return "friend" if entry.get("roll") in ("heal", "buff") else "foe"


def reach_of(entry: dict) -> tuple[int, int]:
    reach = entry.get("range")
    if reach == "touch":
        return 1, 0
    if reach == "self":
        return 0, 0
    return 0, int(reach or 0)


def shown_damage(content: Content, sheet: dict, known: spellbook.Known) -> str:
    entry = spellbook.spell(content, known.id)
    if entry.get("darts"):
        count, die = int(entry["darts"]), entry["dart"]
        sides, plus = die.split("+") if "+" in die else (die, "0")
        n = int(sides.split("d")[0] or 1)
        return f"{count * n}d{sides.split('d')[1]}+{count * int(plus)}"
    if entry.get("roll") == "heal" and entry.get("heal"):
        bonus = mod(sheet["abilities"][known.ability])
        return f"{entry['heal']}{bonus:+d}" if bonus else entry["heal"]
    if entry.get("rays"):
        return f"{entry['rays']} x {entry['damage']}"
    return entry.get("damage", "")


def entries(content: Content, sheet: dict) -> list[dict]:
    out = []
    for known in spellbook.known(content, sheet):
        entry = spellbook.spell(content, known.id)
        if not entry.get("play"):
            continue
        reach, range_ = reach_of(entry)
        out.append(
            {
                "id": known.id,
                "name": entry["name"].lower(),
                "to_hit": spellbook.attack_bonus(sheet, known.ability),
                "damage": shown_damage(content, sheet, known),
                "reach": reach,
                "range": range_,
                "kind": "spell",
                "use": "spell",
                "roll": entry["roll"],
                "bonus": entry.get("cost") == "bonus",
                "aim": aim_of(entry),
                "spell": known.id,
                "level": int(entry.get("level", 0)),
            }
        )
    return out
