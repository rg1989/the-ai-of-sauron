"""An item's worlds (docs/notes/loose-ends.md, piece 1), as a kind's (check_kinds.py): an item of catalog/items.json
may say `"worlds": ["<world id>", ...]`, the worlds it belongs to (game/content/load.py of_world); without it the
item belongs to every world (the heroes' weapons and gear are shared). The check reads the catalogue file itself,
because a campaign's content holds only its own world's items.

    problems(content) -> list[str]
        - a `worlds` that is no list of world ids, or names a world that is no folder of content/worlds/
        - a person of the act who holds, wears or stocks an item of other worlds only
        - a ready hero who holds, wears or carries one
"""

from pathlib import Path

from game.content.load import ContentError, read_json, worlds
from game.content.model import Content


def problems(content: Content) -> list[str]:
    root = Path(content.root)
    try:
        items = read_json(root / "catalog" / "items.json")
    except ContentError as bad:
        return [str(bad)]
    known = set(worlds(root))
    out = []
    for key, item in items.items():
        out += _worlds_problems(key, item.get("worlds"), known)
    return out + _people_problems(content, items) + _hero_problems(content, items)


def _worlds_problems(key: str, named, known: set[str]) -> list[str]:
    if named is None:
        return []
    if not isinstance(named, list) or not named or not all(isinstance(w, str) for w in named):
        return [f"item {key}: worlds is a list of world ids (folders of content/worlds/), not {named!r}"]
    return [f"item {key}: worlds names {w}, which is no world of content/worlds/" for w in named if w not in known]


def _people_problems(content: Content, items: dict) -> list[str]:
    out = []
    for person in content.act.people.values():
        out += _carried(content, items, person.id, _person_things(person))
    return out


def _hero_problems(content: Content, items: dict) -> list[str]:
    out = []
    for hero_id in content.act.ready_heroes:
        sheet = content.heroes.get(hero_id) or {}
        out += _carried(content, items, f"hero {hero_id}", _hero_things(sheet))
    return out


def _person_things(person) -> list[tuple[str, str]]:
    """(how it has it, item id) for each thing a person holds, wears or stocks."""
    things = _worn("holds", person.holds) + _worn("wears", person.wears)
    return things + [("stocks", item) for item in person.stock if isinstance(item, str)]


def _hero_things(sheet: dict) -> list[tuple[str, str]]:
    things = _worn("holds", sheet.get("holds") or {}) + _worn("wears", sheet.get("wears") or {})
    pack = [entry.get("item") for entry in sheet.get("inventory") or [] if isinstance(entry, dict)]
    return things + [("carries", item) for item in pack if isinstance(item, str)]


def _worn(how: str, slots: dict) -> list[tuple[str, str]]:
    out = []
    for slot, held in slots.items():
        item = held.get("item") if isinstance(held, dict) else None
        if isinstance(item, str):
            out.append((f"{how} {slot}", item))
    return out


def _carried(content: Content, items: dict, who: str, things: list[tuple[str, str]]) -> list[str]:
    """A problem for each thing that is an item of the catalogue but not of this campaign's world."""
    world = content.world.get("id", "")
    out = []
    for how, item in things:
        if item in items and item not in content.items:
            others = ", ".join(items[item].get("worlds") or [])
            whose = f"the worlds {others}" if others else "no world"
            out.append(f"{who}: {how} {item}, an item of {whose}, not of {world}")
    return out
