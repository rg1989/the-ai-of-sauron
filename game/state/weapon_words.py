"""A weapon entry's own words for the action panel's tooltip (docs/action-panel.md section 2): its kind, its
properties by the SRD 5.2.1 and the mastery the hero uses with it.

    ability_key(sheet, stats) -> "str" | "dex"      the ability its attack uses (game/rules/weapons.py)
    weapon_about(content, sheet, attack, item) -> str
"""

from game.content.model import Content
from game.rules.armed import OFFHAND
from game.rules.sheet import mod
from game.rules.weapons import MASTERIES_IN_PLAY, THROWN, UNARMED, masteries
from game.state.model import Attack

UNARMED_WORDS = "A punch, kick or headbutt: 1 + your Strength modifier bludgeoning damage."
PLAIN = {"finesse": "Finesse (Strength or Dexterity)", "light": "Light", "two-handed": "Two-handed"}
PLAIN |= {"heavy": "Heavy", "reach": "Reach", "loading": "Loading"}


def ability_key(sheet: dict, stats: dict) -> str:
    scores = sheet["abilities"]
    if stats.get("kind") == "ranged":
        return "dex"
    if "finesse" in stats.get("props", []) and mod(scores["dex"]) > mod(scores["str"]):
        return "dex"
    return "str"


def weapon_about(content: Content, sheet: dict, attack: Attack, item: str | None) -> str:
    if attack.id == UNARMED:
        return UNARMED_WORDS
    if item is None:
        return f"{attack.name[:1].upper()}{attack.name[1:]}: a {attack.kind} attack."
    stats = (content.items.get(item) or {}).get("stats") or {}
    parts = [_lead(attack, stats)] + _props(stats) + _mastery(content, sheet, item, stats)
    return " ".join(part if part.endswith(".") else f"{part}." for part in parts)


def _lead(attack: Attack, stats: dict) -> str:
    kind = f"{str(stats.get('cat', '')).title()} {stats.get('kind', 'melee')} weapon".strip()
    if attack.id.endswith(OFFHAND):
        cost = "part of the Attack action (Nick)" if attack.free else "a bonus action"
        return f"The extra attack of a second Light weapon, {cost}; no ability modifier on its damage"
    if attack.id.endswith(THROWN):
        return f"{kind}, thrown"
    return kind


def _props(stats: dict) -> list[str]:
    out = []
    reach = stats.get("range") or []
    for prop in stats.get("props", []):
        if prop == "versatile":
            out.append(f"Versatile ({stats.get('versatile', '')} in two hands)")
        elif prop == "thrown" and reach:
            out.append(f"Thrown (range {reach[0]} squares, {reach[-1]} at long range)")
        elif prop == "ammunition" and reach:
            out.append(f"Ammunition ({stats.get('ammo', 'ammunition')}s; range {reach[0]} squares, {reach[-1]} long)")
        elif prop in PLAIN:
            out.append(PLAIN[prop])
    return out


def _mastery(content: Content, sheet: dict, item: str, stats: dict) -> list[str]:
    mastery = stats.get("mastery")
    if not mastery or item not in masteries(sheet, content):
        return []
    found = content.rules.get("combat", {}).get("masteries", {}).get(mastery, {})
    label = found.get("label", mastery.title())
    text = found.get("text", "").rstrip(".")
    later = "" if mastery in MASTERIES_IN_PLAY else " (not in play yet)"
    return [f"Mastery {label}{later}: {text}" if text else f"Mastery {label}{later}"]
