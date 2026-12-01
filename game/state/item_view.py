"""An item as the sheet and the inventory show it (docs/heroes.md section 2).

    item_view(content, held, in_fight) -> {"item", "skin", "name", "kind", "icon", "lines", "weight", "slots"}

`lines` are the item card's lines in the book's words (damage and type, the weapon's category, its properties and
mastery; an armour's AC, its category, its Strength and Stealth); `slots` is where the hero may put it now
(game/rules/gear.py: no armour change in a fight); `icon` is a file name in web/icons/ without ".jpg".
"""

from game.content.model import Content
from game.rules.gear import kind_of, slots_for
from game.rules.weapons import MASTERIES_IN_PLAY
from game.state.model import Held

RANGED_PROPS = ("thrown", "ammunition")


def item_view(content: Content, held: Held, in_fight: bool) -> dict:
    item = content.items.get(held.item, {}) or {}
    stats = item.get("stats") or {}
    kind = kind_of(content, held.item)
    return {
        "item": held.item,
        "skin": held.skin or item.get("skin"),
        "name": title(item.get("name", held.item)),
        "kind": kind,
        "icon": item.get("icon", "purse"),
        "lines": _lines(content, item, stats, kind),
        "weight": stats.get("weight", item.get("weight", 0)),
        "slots": slots_for(content, held.item, in_fight),
    }


def title(name: str) -> str:
    return name[:1].upper() + name[1:]


def _lines(content: Content, item: dict, stats: dict, kind: str) -> list[str]:
    if kind == "weapon":
        return _weapon_lines(content, stats)
    if kind == "armour":
        return _armour_lines(stats)
    if kind == "shield":
        return [f"+{stats.get('ac', 2)} AC", "Shield"]
    return [item["about"]] if item.get("about") else []


def _weapon_lines(content: Content, stats: dict) -> list[str]:
    cat = title(stats.get("cat", "simple"))
    props = [_prop(p, stats) for p in stats.get("props", [])]
    mastery = stats.get("mastery")
    if mastery:
        masteries = content.rules.get("combat", {}).get("masteries", {})
        label = masteries.get(mastery, {}).get("label", title(mastery))
        props.append(label if mastery in MASTERIES_IN_PLAY else f"{label} (not in play yet)")
    lines = [f"{stats.get('damage', '')} {stats.get('type', '')}".strip(), f"{cat} {stats.get('kind', 'melee')} weapon"]
    if "heavy" in stats.get("props", []):
        word = "Dexterity" if stats.get("kind") == "ranged" else "Strength"
        lines.append(f"Heavy: disadvantage under {word} 13")
    return lines + ([" · ".join(props)] if props else [])


def _prop(prop: str, stats: dict) -> str:
    words = "-".join(part.title() for part in prop.split("-"))
    if prop == "versatile" and stats.get("versatile"):
        return f"{words} ({stats['versatile']})"
    if prop in RANGED_PROPS and stats.get("range"):
        near, far = stats["range"]
        return f"{words} ({near}/{far})"
    return words


def _armour_lines(stats: dict) -> list[str]:
    cat = stats.get("cat", "light")
    ac = {"light": f"AC {stats.get('ac')} + Dex", "medium": f"AC {stats.get('ac')} + Dex (max 2)"}
    lines = [ac.get(cat, f"AC {stats.get('ac')}"), f"{title(cat)} armour"]
    if stats.get("str"):
        lines.append(f"Strength {stats['str']}")
    if stats.get("stealth") == "disadvantage":
        lines.append("Stealth: disadvantage")
    return lines
