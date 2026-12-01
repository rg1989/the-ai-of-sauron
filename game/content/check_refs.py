"""Every name the content uses points at something: a person's kind, model, items, skins and voice; a kind's model;
an item's skin; a ready hero's model, voice and gear; a quest's giver; the companion.

    problems(content, voices_file) -> list[str]      (voices: game/content/check_voices.py)
"""

from game.content import check_voices
from game.content.model import Content

SIDES = {"hero", "friend", "foe", "neutral"}
# How an item or attack is used: picks the move on the board (docs/contracts.md 1.6). Weapons: staff chops, blade
# slashes, dagger stabs, spear thrusts, axe hacks, bow shoots, thrown throws, spell casts; creatures: claws swipe,
# bite, slam; food is thrown or eaten; shield and armor are worn; trinket is only carried.
USES = {
    "staff",
    "blade",
    "dagger",
    "spear",
    "axe",
    "bow",
    "thrown",
    "spell",
    "claws",
    "bite",
    "slam",
    "food",
    "shield",
    "armor",
    "trinket",
}
HERO_KEYS = (
    "id",
    "name",
    "species",
    "class",
    "level",
    "xp",
    "abilities",
    "prof",
    "hp",
    "ac",
    "speed",
    "init",
    "attacks",
    "checks",
    "holds",
    "wears",
    "inventory",
    "model",
    "voice",
    "looks",
    "backstory",
    "tall",
)


def problems(content: Content, voices_file) -> list[str]:
    out = []
    for person in content.act.people.values():
        out += person_problems(content, person)
    for key, kind in content.kinds.items():
        out += kind_problems(content, key, kind)
    for key, item in content.items.items():
        out += item_problems(content, key, item)
    for hero_id in content.act.ready_heroes:
        out += hero_problems(content, hero_id, content.heroes.get(hero_id, {}))
    out += act_problems(content)
    out += check_voices.problems(content, voices_file)
    return out


def held_problems(content: Content, who: str, worn: dict) -> list[str]:
    """Each {"item", "skin"?} a figure holds, wears or carries names a catalogue item and a skin."""
    out = []
    for slot, held in worn.items():
        item = content.items.get(held.get("item"))
        if not item:
            out.append(f"{who}: {slot} item {held.get('item')} is not in catalog/items.json")
            continue
        skin = held.get("skin") or item.get("skin")
        if skin not in content.skins:
            out.append(f"{who}: {slot} skin {skin} is not in catalog/skins.json")
    return out


def attack_problems(who: str, attacks: list) -> list[str]:
    return [
        f"{who}: attack {a.get('id')} has use {a.get('use')!r}, not one of USES"
        for a in attacks
        if a.get("use") not in USES
    ]


def person_problems(content: Content, person) -> list[str]:
    who = f"person {person.id}"
    out = []
    if person.kind != "person" and person.kind not in content.kinds:
        out.append(f"{who}: kind {person.kind} is not in catalog/kinds.json")
    if person.model not in content.figures:
        out.append(f"{who}: model {person.model} is not in catalog/figures.json")
    if person.voice not in content.voices:
        out.append(f"{who}: voice {person.voice} is not in catalog/voices.json")
    if person.zone not in content.zones:
        out.append(f"{who}: zone {person.zone} is not a built zone of the act")
    if person.side not in SIDES:
        out.append(f"{who}: side {person.side} is not one of {sorted(SIDES)}")
    if person.follows not in (None, "party"):
        out.append(f"{who}: follows {person.follows!r}: only 'party'")
    out += held_problems(content, who, {**person.holds, **person.wears})
    out += held_problems(content, who, {f"stock {i}": {"item": item} for i, item in enumerate(person.stock)})
    for key in ("hp", "ac", "speed"):
        if not isinstance(person.stats.get(key), int):
            out.append(f"{who}: stats.{key} is missing")
    return out + attack_problems(who, person.stats.get("attacks", []))


def kind_problems(content: Content, key: str, kind: dict) -> list[str]:
    who = f"kind {key}"
    out = [] if kind.get("model") in content.figures else [f"{who}: model {kind.get('model')} is not a figure"]
    if kind.get("spawnable") and kind.get("voice") not in content.voices:
        out.append(f"{who}: a kind the DM may spawn needs a voice in catalog/voices.json")
    return out + attack_problems(who, kind.get("stats", {}).get("attacks", []))


def item_problems(content: Content, key: str, item: dict) -> list[str]:
    out = [] if item.get("skin") in content.skins else [f"item {key}: skin {item.get('skin')} is not a skin"]
    if item.get("use") not in USES:
        out.append(f"item {key}: use {item.get('use')!r} is not one of USES")
    return out


def hero_problems(content: Content, hero_id: str, sheet: dict) -> list[str]:
    who = f"hero {hero_id}"
    if not sheet:
        return [f"{who}: no sheet in content/heroes/{hero_id}.json"]
    out = [f"{who}: no {key}" for key in HERO_KEYS if key not in sheet]
    if sheet.get("model") not in content.figures:
        out.append(f"{who}: model {sheet.get('model')} is not in catalog/figures.json")
    if sheet.get("voice") not in content.voices:
        out.append(f"{who}: voice {sheet.get('voice')} is not in catalog/voices.json")
    out += held_problems(content, who, {**sheet.get("holds", {}), **sheet.get("wears", {})})
    out += held_problems(content, who, {f"inventory {i}": held for i, held in enumerate(sheet.get("inventory", []))})
    return out + attack_problems(who, sheet.get("attacks", []))


def act_problems(content: Content) -> list[str]:
    act, out = content.act, []
    companion = act.people.get(act.companion) if act.companion else None
    if act.companion and (not companion or companion.follows != "party"):
        out.append(f"act: the companion {act.companion} must be a person who follows the party")
    for quest in act.quests:
        if quest.get("giver") and quest["giver"] not in act.people:
            out.append(f"quest {quest.get('id')}: giver {quest['giver']} is not a person of the act")
    starts = [entry["zone"] for entry in act.zones if entry.get("start")]
    if len(starts) != 1 or starts[0] not in content.zones:
        out.append(f"act: exactly one built zone must be the start (found {starts})")
    return out
