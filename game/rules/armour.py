"""Armour Class, armour training and the price of armour, by the SRD 5.2.1 (docs/heroes.md section 1).

    armour_class(sheet, holds, wears, content) -> (ac, "chain shirt, shield")
    speed_penalty(sheet, wears, content) -> squares lost (heavy armour without its Strength: 10 ft, 2 squares)
    warnings(sheet, holds, wears, content) -> the sentences the sheet shows
    untrained(sheet, wears, content) -> True when the body armour is one the hero is not trained in
    stealth_note(wears, content) -> "Chain mail: disadvantage on Stealth" for armour with that price, else None
    trained_in(sheet, content) -> {"armor": [...], "weapons": [...]}  the class's, with a cleric's Divine Order

Light armour adds the Dexterity modifier, medium at most +2, heavy none; no armour is 10 + Dexterity (a barbarian's
Unarmored Defense adds Constitution). A shield in a hand adds its 2 when the hero is trained with shields. The
Defense style adds 1 while the hero wears armour. Untrained armour: disadvantage on every d20 test of Strength or
Dexterity and no spells (game/rules/attack.py, game/table/stagehand.py check).
"""

from game.content.model import Content

HEAVY_SLOW = 2  # squares: the book's 10 ft


def mod(score) -> int:
    return (int(score) - 10) // 2


def stats_of(content: Content, item_id: str | None) -> dict:
    return (content.items.get(item_id or "", {}) or {}).get("stats") or {}


def body_of(wears: dict, content: Content) -> str | None:
    """The body armour worn, or None."""
    held = wears.get("body")
    if held is None or stats_of(content, held.item).get("cat") not in ("light", "medium", "heavy"):
        return None
    return held.item


def shield_of(holds: dict, content: Content) -> str | None:
    return next((h.item for h in holds.values() if stats_of(content, h.item).get("cat") == "shield"), None)


def trained_in(sheet: dict, content: Content) -> dict:
    klass = content.rules.get("classes", {}).get(sheet.get("class"), {})
    order = klass.get("orders", {}).get(order_of(sheet, klass), {})
    return {
        "armor": list(klass.get("armor", [])) + list(order.get("armor", [])),
        "weapons": list(klass.get("weapons", [])) + list(order.get("weapons", [])),
    }


def order_of(sheet: dict, klass: dict) -> str | None:
    return (sheet.get("picks") or {}).get("order") or klass.get("default", {}).get("order")


def untrained(sheet: dict, wears: dict, content: Content) -> bool:
    body = body_of(wears, content)
    return body is not None and stats_of(content, body)["cat"] not in trained_in(sheet, content)["armor"]


def _shield_counts(sheet: dict, holds: dict, content: Content) -> bool:
    return shield_of(holds, content) is not None and "shield" in trained_in(sheet, content)["armor"]


def armour_class(sheet: dict, holds: dict, wears: dict, content: Content) -> tuple[int, str]:
    scores = sheet["abilities"]
    dex = mod(scores["dex"])
    body = body_of(wears, content)
    parts = []
    if body is None:
        ac = 10 + dex + (mod(scores["con"]) if sheet.get("class") == "barbarian" else 0)
    else:
        stats = stats_of(content, body)
        ac = int(stats["ac"]) + {"light": dex, "medium": min(dex, 2)}.get(stats["cat"], 0)
        parts.append(content.items[body].get("name", body))
        if "defense" in sheet.get("feats", []):
            ac += 1
    shield = shield_of(holds, content)
    if shield is not None and _shield_counts(sheet, holds, content):
        ac += int(stats_of(content, shield).get("ac", 2))
        parts.append(content.items[shield].get("name", shield))
    return ac, ", ".join(parts) or "no armour"


def speed_penalty(sheet: dict, wears: dict, content: Content) -> int:
    need = stats_of(content, body_of(wears, content)).get("str")
    if need and int(sheet["abilities"]["str"]) < int(need):
        return HEAVY_SLOW
    return 0


def warnings(sheet: dict, holds: dict, wears: dict, content: Content) -> list[str]:
    name = sheet.get("name", "The hero")
    out = []
    body = body_of(wears, content)
    if body is not None and untrained(sheet, wears, content):
        armour = content.items[body].get("name", body)
        out.append(f"{name} is not trained in {armour}: disadvantage on Strength and Dexterity rolls, and no spells.")
    need = stats_of(content, body).get("str")
    if body is not None and speed_penalty(sheet, wears, content):
        out.append(f"{content.items[body].get('name', body)} needs Strength {need}: speed is 10 ft (2 squares) less.")
    shield = shield_of(holds, content)
    if shield is not None and not _shield_counts(sheet, holds, content):
        out.append(f"{name} is not trained with a shield: it gives no AC.")
    return out


def stealth_note(wears: dict, content: Content) -> str | None:
    """Armour whose Stealth column says Disadvantage: the wearer's Dexterity (Stealth) checks have it."""
    worn = body_of(wears, content)
    if worn is None or stats_of(content, worn).get("stealth") != "disadvantage":
        return None
    name = (content.items.get(worn) or {}).get("name", worn)
    return f"{name[:1].upper()}{name[1:]}: disadvantage on Stealth"
