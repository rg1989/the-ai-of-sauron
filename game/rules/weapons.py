"""A hero's weapon attacks: what it holds, what it can draw from the pack, and the Unarmed Strike (SRD 5.2.1).

    weapon_attacks(sheet, holds, pack, content, prof) -> [attack dict]
        {id, name, item, to_hit, damage, type, reach, range, kind, use, notes, drawn, hand}

An attack's id is its item's id ("dagger"), "<item>-thrown" for a thrown weapon's throw, or "unarmed-strike". The
ability is Strength, Dexterity for a ranged weapon, the better of the two for a finesse one; the proficiency bonus
is added only when the class trains the weapon; Archery adds 2 to a ranged weapon. Versatile: the bigger die while
the other hand is free. Two-handed: only with the other hand free, or with a thing that is no shield in it (that
thing is stowed as part of the attack). A weapon in the pack is readied as part of the
attack (`drawn`, the `hand` it goes to: game/rules/readying.py, the held things are stowed), so it is offered
whenever it can be readied, with the numbers it has then (a versatile weapon alone in the hands: its bigger die).
Range is the normal range in squares. Held weapons come first (right, left), then the pack's, then the Unarmed
Strike.
"""

from game.content.model import Content
from game.rules import readying
from game.rules.ammo import has_ammo
from game.rules.armed import OFFHAND, melee_use
from game.rules.armour import trained_in

THROWN = "-thrown"
UNARMED = "unarmed-strike"
HANDS = ("right", "left")
WEAPON_KINDS = ("melee", "ranged")
MASTERIES_IN_PLAY = frozenset({"graze", "vex", "sap", "slow", "push", "nick"})  # masteries.py, turn_cost.py


def mod(score) -> int:
    return (int(score) - 10) // 2


def is_weapon(content: Content, item_id: str) -> bool:
    return _stats(content, item_id).get("kind") in WEAPON_KINDS


def _stats(content: Content, item_id: str) -> dict:
    return (content.items.get(item_id, {}) or {}).get("stats") or {}


def weapon_attacks(sheet: dict, holds: dict, pack: list, content: Content, prof: int) -> list[dict]:
    out: list[dict] = []
    for hand in HANDS:
        held = holds.get(hand)
        if held is not None and is_weapon(content, held.item) and has_ammo(holds, pack, content, held.item):
            out += _of_held_weapon(sheet, holds, content, prof, held, hand)
    for held in pack:
        if is_weapon(content, held.item) and has_ammo(holds, pack, content, held.item):
            out += _of_pack_weapon(sheet, holds, content, prof, held)
    out += offhand_attacks(sheet, holds, content, prof)
    out.append(unarmed(sheet, prof))
    return _first_of_each(out)


def _of_held_weapon(sheet: dict, holds: dict, content: Content, prof: int, held, hand: str) -> list[dict]:
    """A weapon in a hand; a two-handed one beside a thing that is no shield frees that hand as part of the attack
    (game/rules/readying.py), so it is offered with both hands."""
    ready = readying.plan(holds, content, held.item)
    if ready is None:
        return []
    after = readying.holds_after(holds, ready, held)
    return _of_weapon(sheet, content, prof, held.item, hand, _other_free(after, hand), drawn=False)


def _of_pack_weapon(sheet: dict, holds: dict, content: Content, prof: int, held) -> list[dict]:
    """A weapon in the pack, with the numbers it has once readied (game/rules/readying.py); none when it cannot be."""
    ready = readying.plan(holds, content, held.item)
    if ready is None:
        return []
    after = readying.holds_after(holds, ready, held)
    return _of_weapon(sheet, content, prof, held.item, ready.hand, _other_free(after, ready.hand), drawn=True)


def _first_of_each(found: list[dict]) -> list[dict]:
    """One attack an id (two daggers carried: one dagger attack), the first found."""
    seen, out = set(), []
    for attack in found:
        if attack["id"] not in seen:
            seen.add(attack["id"])
            out.append(attack)
    return out


def _other_free(holds: dict, hand: str) -> bool:
    other = HANDS[1 - HANDS.index(hand)]
    return holds.get(other) is None


def _of_weapon(sheet, content, prof, item_id, hand, other_free, drawn) -> list[dict]:
    stats = _stats(content, item_id)
    props = stats.get("props", [])
    if "two-handed" in props and not other_free:
        return []
    base = {"item": item_id, "drawn": drawn, "hand": hand, "type": stats.get("type", "")}
    name = content.items[item_id].get("name", item_id)
    to_hit, bonus = _numbers(sheet, content, prof, item_id, stats)
    two = "two-handed" in props or ("versatile" in props and other_free)
    die = stats.get("versatile") if "versatile" in props and other_free else stats["damage"]
    notes = _notes(sheet, content, item_id, two)
    first = {
        **base,
        "id": item_id,
        "name": name,
        "to_hit": to_hit,
        "damage": damage_of(die, bonus),
        "notes": notes,
        **_reach(stats, content.items[item_id]),
    }
    if "thrown" not in props:
        return [first]
    throw = {
        **base,
        "id": f"{item_id}{THROWN}",
        "name": f"thrown {name}",
        "to_hit": to_hit,
        "damage": damage_of(stats["damage"], bonus),
        "notes": _notes(sheet, content, item_id, False),
        "kind": "ranged",
        "use": "thrown",
        "reach": 0,
        "range": int(stats.get("range", [4])[0]),
    }
    return [first, throw]


def _reach(stats: dict, item: dict) -> dict:
    if stats["kind"] == "ranged":
        return {"kind": "ranged", "use": item.get("use", "bow"), "reach": 0, "range": int(stats["range"][0])}
    return {"kind": "melee", "use": melee_use(item, "blade"), "reach": 1, "range": 0}


def _numbers(sheet: dict, content: Content, prof: int, item_id: str, stats: dict) -> tuple[int, int]:
    scores = sheet["abilities"]
    strength, dex = mod(scores["str"]), mod(scores["dex"])
    if stats["kind"] == "ranged":
        ability = dex
    elif "finesse" in stats.get("props", []):
        ability = max(strength, dex)
    else:
        ability = strength
    to_hit = ability + (prof if trained(sheet, content, item_id) else 0)
    if stats["kind"] == "ranged" and "archery" in sheet.get("feats", []):
        to_hit += 2
    return to_hit, ability


def ability_mod(sheet: dict, content: Content, item_id: str) -> int:
    """The ability modifier an attack with this weapon uses (Strength, Dexterity, or the better for Finesse)."""
    return _numbers(sheet, content, 0, item_id, _stats(content, item_id))[1]


def trained(sheet: dict, content: Content, item_id: str) -> bool:
    stats = _stats(content, item_id)
    kinds = trained_in(sheet, content)["weapons"]
    if stats.get("cat") in kinds or item_id in kinds:
        return True
    nimble = {"finesse", "light"} & set(stats.get("props", []))
    return "martial_finesse_or_light" in kinds and stats.get("cat") == "martial" and bool(nimble)


def heavy_note(sheet: dict, content: Content, item_id: str) -> str | None:
    """Heavy (SRD 5.2.1): disadvantage on attack rolls with a Heavy melee weapon under Strength 13, a Heavy ranged
    weapon under Dexterity 13. The words of it for this hero, or None."""
    stats = _stats(content, item_id)
    if "heavy" not in stats.get("props", []):
        return None
    key, word = ("dex", "Dexterity") if stats.get("kind") == "ranged" else ("str", "Strength")
    if int(sheet["abilities"][key]) >= 13:
        return None
    return f"Heavy: disadvantage ({word} under 13)"


def damage_of(die: str, bonus: int) -> str:
    return f"{die}{bonus:+d}" if bonus else die


def masteries(sheet: dict, content: Content) -> list[str]:
    """The weapons whose mastery the hero uses: its picks, else its class's defaults (Weapon Mastery only)."""
    if "weapon-mastery" not in sheet.get("features", []):
        return []
    if sheet.get("mastery"):
        return list(sheet["mastery"])
    klass = content.rules.get("classes", {}).get(sheet.get("class"), {})
    return list(klass.get("default", {}).get("mastery", []))


def _notes(sheet: dict, content: Content, item_id: str, two: bool) -> str:
    parts = ["two hands"] if two else []
    heavy = heavy_note(sheet, content, item_id)
    if heavy:
        parts.append(heavy)
    mastery = _stats(content, item_id).get("mastery")
    if mastery and item_id in masteries(sheet, content):
        label = content.rules.get("combat", {}).get("masteries", {}).get(mastery, {}).get("label", mastery.title())
        parts.append(label if mastery in MASTERIES_IN_PLAY else f"{label} (not in play yet)")
    return " · ".join(parts)


def offhand_attacks(sheet: dict, holds: dict, content: Content, prof: int) -> list[dict]:
    """The extra attack of the Light property (a bonus action): a Light weapon in each hand, either one may be the
    second. Its damage has no ability modifier unless that is negative; Two-Weapon Fighting adds it. With the Nick
    mastery of the second weapon it is part of the Attack action instead (`free`: no bonus action)."""
    light = {}
    for hand in HANDS:
        held = holds.get(hand)
        if (
            held is not None
            and is_weapon(content, held.item)
            and "light" in _stats(content, held.item).get("props", [])
        ):
            light[hand] = held.item
    if len(light) < 2:
        return []
    return [_offhand(sheet, content, prof, hand, item_id) for hand, item_id in light.items()]


def _offhand(sheet: dict, content: Content, prof: int, hand: str, item_id: str) -> dict:
    stats = _stats(content, item_id)
    to_hit, bonus = _numbers(sheet, content, prof, item_id, stats)
    if bonus > 0 and "two-weapon-fighting" not in sheet.get("feats", []):
        bonus = 0
    nick = stats.get("mastery") == "nick" and item_id in masteries(sheet, content)
    cost = "part of the Attack action" if nick else "bonus action"
    notes = " · ".join(part for part in (cost, _notes(sheet, content, item_id, False)) if part)
    return {
        "id": f"{item_id}{OFFHAND}",
        "name": f"{content.items[item_id].get('name', item_id)} (off hand)",
        "item": item_id,
        "to_hit": to_hit,
        "damage": damage_of(stats["damage"], bonus),
        "type": stats.get("type", ""),
        "kind": "melee",
        "use": content.items[item_id].get("use", "blade"),
        "reach": 1,
        "range": 0,
        "notes": notes,
        "drawn": False,
        "hand": hand,
        "bonus": not nick,
        "free": nick,  # Nick: inside the Attack action, once a turn (game/rules/turn_cost.py)
    }


def unarmed(sheet: dict, prof: int) -> dict:
    strength = mod(sheet["abilities"]["str"])
    return {
        "id": UNARMED,
        "name": "unarmed strike",
        "item": None,
        "to_hit": strength + prof,
        "damage": str(max(0, 1 + strength)),
        "type": "bludgeoning",
        "kind": "melee",
        "use": "unarmed",
        "reach": 1,
        "range": 0,
        "notes": "",
        "drawn": False,
        "hand": None,
    }
