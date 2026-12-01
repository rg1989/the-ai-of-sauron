"""A thing thrown at a figure that harms only some kinds (churchyard notes: holy water "burns only in words"). An item
of the catalogue may say in its stats `"thrown_at": {"tags": ["fiend", "undead"], "damage": "2d8", "type":
"radiant", "range": 4}`: a hero who holds it or carries it in the pack has an attack with it, its id the item's own
("holy-water": the DM names one thing; in the final play it asked for "holy-water" while the attack was
"holy-water-flask", and a dagger was rolled), a ranged attack with Dexterity and proficiency out to `range`
squares (SRD 5.2.1 Holy Water: 20 feet, 2d8 Radiant to a Fiend or an Undead). The damage lands only on a figure
whose kind carries one of the tags (content/catalog/kinds.json `"tags"`); on anyone else the flask breaks
harmlessly. Hit or miss, the flask is used up: it leaves the hand (or the pack) and lies nowhere.

    rule_of(content, item_id) -> dict | None    an item's thrown_at
    flask_attacks(sheet, holds, pack, content, prof) -> [attack dict]   (game/rules/sheet.py numbers)
    against(content, attack, target, damage) -> (damage, notes)          the damage a target takes from it
    use_up(game, content, fig, attack)          the flask is gone (the hero's numbers follow: sheets.refresh)
"""

from game.content.model import Content
from game.state.model import Attack, Figure, Game

HANDS = ("right", "left")


def rule_of(content: Content, item_id: str) -> dict | None:
    rule = ((content.items.get(item_id) or {}).get("stats") or {}).get("thrown_at")
    return rule if isinstance(rule, dict) else None


def flask_attacks(sheet: dict, holds: dict, pack: list, content: Content, prof: int) -> list[dict]:
    dex = (int(sheet["abilities"]["dex"]) - 10) // 2
    out, seen = [], set()
    for held in [*(holds[h] for h in HANDS if h in holds), *pack]:
        rule = rule_of(content, held.item)
        if rule is None or held.item in seen:
            continue
        seen.add(held.item)
        out.append(_attack(content, held.item, rule, dex + prof))
    return out


def _attack(content: Content, item_id: str, rule: dict, to_hit: int) -> dict:
    return {
        "id": item_id,
        "name": content.items[item_id].get("name", item_id),
        "item": item_id,
        "to_hit": to_hit,
        "damage": rule["damage"],
        "type": rule.get("type", ""),
        "kind": "ranged",
        "use": "thrown",
        "reach": 1,
        "range": int(rule.get("range", 4)),
        "notes": "",
        "drawn": False,
        "hand": None,
    }


def against(content: Content, attack: Attack, target: Figure, damage: int) -> tuple[int, list[str]]:
    rule = rule_of(content, attack.id)
    if rule is None or damage <= 0:
        return damage, []
    tags = set((content.kinds.get(target.kind) or {}).get("tags") or ())
    if tags & set(rule.get("tags") or ()):
        return damage, []
    return 0, [f"The {attack.name} does not burn {target.name}"]


def use_up(game: Game, content: Content, fig: Figure, attack: Attack) -> None:
    item_id = attack.id
    if rule_of(content, item_id) is None:
        return
    hand = next((h for h in HANDS if h in fig.holds and fig.holds[h].item == item_id), None)
    if hand is not None:
        del fig.holds[hand]
    else:
        at = next((i for i, held in enumerate(fig.pack) if held.item == item_id), None)
        if at is None:
            return
        fig.pack.pop(at)
    from game.rules.sheets import refresh  # sheets builds its numbers with this file

    refresh(game, content, fig)
