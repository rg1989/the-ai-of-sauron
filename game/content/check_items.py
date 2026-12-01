"""Every thing the content lets a hero have can be had, and every thing a figure wears can be seen.

    problems(content) -> list[str]

- No object hands out a thing: an object is scenery, and only `give` (from a hand, a pack or a person's stock) and
  `pick_up` (from the ground) move an item (docs/integration.md section 5). "Take an apple" is a broken promise.
- No zone has a chest: nothing can be found in one, so a chest on the board is loot the DM would have to invent.
- A worn item drawn by the figure's own model (skin build "none") must be in the figure's looks: the item's
  `shows` words (else its name) appear in it. Leather armour under a ball gown is not on the board.
- A ready hero's `armor` (the body armour that sets its AC, seen or not) is an armour item.
- A skin's `turn` (how the board stands a generated model up, web/js/board/figures/props.js) is three numbers of
  degrees.
"""

import re

from game.content.model import Content
from game.rules.grid import cell_name

TAKING = re.compile(r"^\s*(take|borrow|grab|pocket|pry|prise|steal|pick up|help yourself)\b", re.I)
CONTAINERS = {"chest"}


def problems(content: Content) -> list[str]:
    out = []
    for zone in content.zones.values():
        out += object_problems(zone)
        out += container_problems(zone)
    for person in content.act.people.values():
        out += worn_problems(content, f"person {person.id}", person.wears, person.looks)
    for hero_id in content.act.ready_heroes:
        sheet = content.heroes.get(hero_id, {})
        looks = content.figures.get(sheet.get("model"), {}).get("looks", sheet.get("looks", ""))
        out += worn_problems(content, f"hero {hero_id}", sheet.get("wears", {}), looks)
        out += armor_problems(content, hero_id, sheet)
    out += turn_problems(content)
    return out


def object_problems(zone) -> list[str]:
    return [
        f"zone {zone.id}: object {cell_name(cell)} ({entry.get('name')}): '{use}' hands out a thing, but an object "
        "gives nothing (only give and pick_up move items)"
        for cell, entry in zone.objects.items()
        for use in entry.get("uses", [])
        if TAKING.search(use)
    ]


def container_problems(zone) -> list[str]:
    out = []
    for y, row in enumerate(zone.rows):
        for x, char in enumerate(row):
            if zone.legend.get(char) in CONTAINERS:
                out.append(f"zone {zone.id}: a chest at {cell_name((x, y))}: chests are not in the slice")
    return out


def worn_problems(content: Content, who: str, wears: dict, looks: str) -> list[str]:
    out = []
    for slot, held in wears.items():
        item = content.items.get(held.get("item"), {})
        skin = content.skins.get(held.get("skin") or item.get("skin"), {})
        if skin.get("build") != "none":
            continue
        shows = item.get("shows") or [item.get("name", "")]
        if not any(word.lower() in looks.lower() for word in shows):
            out.append(
                f"{who}: wears {item.get('name')} ({slot}), which its model would have to show, but its looks "
                f"has none of {shows}"
            )
    return out


def armor_problems(content: Content, hero_id: str, sheet: dict) -> list[str]:
    armor = sheet.get("armor")
    if armor is None or content.items.get(armor, {}).get("use") == "armor":
        return []
    return [f"hero {hero_id}: armor {armor} is not an armour item of catalog/items.json"]


def turn_problems(content: Content) -> list[str]:
    return [
        f"skin {key}: turn {skin['turn']!r} is not three numbers of degrees [x, y, z]"
        for key, skin in content.skins.items()
        if "turn" in skin and not _three_numbers(skin["turn"])
    ]


def _three_numbers(turn) -> bool:
    numbers = isinstance(turn, list) and len(turn) == 3
    return numbers and all(isinstance(n, int | float) and not isinstance(n, bool) for n in turn)
