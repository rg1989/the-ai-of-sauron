"""Locked doors that open (package G1, rule 2). A door's `lock` is a DC (today's lock: shut, and nothing in play opens
it) or a story lock `{"key": "<item id>" | null}`; `kept_by` names the people who keep it. A story lock opens for
good in two ways: a hero who carries its key walks through it (the key stays with the hero), or the DM's `unlock`,
accepted only when one of its keepers stands within KEEPER_NEAR squares of the door or of a hero, or a hero here
carries its key. An unlocked door stands open (Game.doors_open: sight, paths and the board follow) and is kept in
Game.doors_unlocked as "<zone>:<first cell>".

    changeable(content) -> bool                        a built zone of the act has a story lock: unlock is offered
    find(zone, text) -> Door | None                    a door by any of its squares' names or by its name
    named(content, text) -> [(zone id, Door)]          the story-locked doors of the act's zones a name means
    unlocked(game, zone_id, door) -> bool
    opens_for(door, figure) -> bool                    the figure carries the door's key
    why_not(game, content, zone, door) -> str | None   the DM's unlock: the reason it is refused, else None
    unlock(game, zone, door) -> None                   unlocked and open, for good
    unlock_on_the_way(game, zone, me, steps)           a walk of a key's bearer through its door unlocks it
"""

import re

from game.content.model import Content, Door, Zone
from game.rules.grid import cell_name, distance, parse_cell
from game.state.model import Figure, Game

KEEPER_NEAR = 3  # squares from the door or from a hero a keeper stands within to open it
SQUARE_AFTER = re.compile(r"^.*\(\s*([A-Za-z]{1,2}\d{1,3})\s*\)$")  # "the church door (AH10)" -> "AH10"


def changeable(content: Content) -> bool:
    return any(door.opens for zone in content.zones.values() for door in zone.doors)


def key_of(zone_id: str, door: Door) -> str:
    return f"{zone_id}:{cell_name(door.cells[0])}"


def open_cells(game: Game, zone_id: str | None = None) -> frozenset[tuple[int, int]]:
    """Open door squares for `zone_id` (default: the party's current zone)."""
    if zone_id is None or zone_id == game.zone:
        return frozenset(tuple(c) for c in game.doors_open)
    return frozenset(tuple(c) for c in game.doors_open_by_zone.get(zone_id, []))


def add_open(game: Game, zone_id: str, cells) -> None:
    """Record `cells` as open doors in `zone_id`."""
    target = game.doors_open if zone_id == game.zone else game.doors_open_by_zone.setdefault(zone_id, [])
    existing = {tuple(c) for c in target}
    for cell in cells:
        pt = tuple(cell)
        if pt not in existing:
            target.append(pt)
            existing.add(pt)


def switch_zone(game: Game, dest_zone: str) -> None:
    """Save the current zone's open doors and load `dest_zone`'s into `game.doors_open`."""
    if game.zone == dest_zone:
        return
    if game.zone:
        if game.doors_open:
            game.doors_open_by_zone[game.zone] = [tuple(c) for c in game.doors_open]
        else:
            game.doors_open_by_zone.pop(game.zone, None)
    game.doors_open = [tuple(c) for c in game.doors_open_by_zone.get(dest_zone, [])]


def unlocked(game: Game, zone_id: str, door: Door) -> bool:
    return key_of(zone_id, door) in game.doors_unlocked


def find(zone: Zone, text: str) -> Door | None:
    """By a square's name, by the door's name, or as the DM's LOCKED DOORS line gives it: "the church door (AH10)"
    (a playtest: the DM copied the line)."""
    text = str(text).strip()
    named = SQUARE_AFTER.match(text)
    if named:
        text = named.group(1)
    try:
        cell = parse_cell(text)
    except ValueError:
        cell = None
    for door in zone.doors:
        if cell in door.cells or _plain(door.name) == _plain(text):
            return door
    return None


def named(content: Content, text: str) -> list[tuple[str, Door]]:
    found = []
    for zone_id in (entry["zone"] for entry in content.act.zones if entry["zone"] in content.zones):
        door = find(content.zones[zone_id], text)
        if door is not None and door.opens:
            found.append((zone_id, door))
    return found


def _plain(name: str) -> str:
    return " ".join(str(name).lower().split()).removeprefix("the ")


def carried(figure: Figure) -> list[str]:
    """Every item the figure holds, wears or carries in its pack."""
    return [held.item for held in (*figure.holds.values(), *figure.wears.values(), *figure.pack)]


def opens_for(door: Door, figure: Figure | None) -> bool:
    return figure is not None and door.opens and door.key is not None and door.key in carried(figure)


def why_not(game: Game, content: Content, zone: Zone, door: Door) -> str | None:
    name = _upper(door.name)
    if not door.locked:
        return f"{name} is not locked."
    if unlocked(game, zone.id, door) or any(c in open_cells(game, zone.id) for c in door.cells):
        return f"{name} stands open already."
    if not door.opens:
        return f"Nothing in this story opens {door.name}: it stays shut."
    heroes = [f for f in game.here() if f.side == "hero"]
    if any(opens_for(door, hero) for hero in heroes) or _keeper_near(game, door, heroes):
        return None
    return _nobody(content, door)


def _keeper_near(game: Game, door: Door, heroes: list[Figure]) -> bool:
    spots = [*door.cells, *(hero.cell for hero in heroes)]
    for keeper in (game.figures.get(fid) for fid in door.kept_by):
        if keeper is not None and keeper.status == "here" and keeper.zone == game.zone:
            if any(distance(keeper.cell, spot) <= KEEPER_NEAR for spot in spots):
                return True
    return False


def _nobody(content: Content, door: Door) -> str:
    keepers = [content.act.people[fid].name for fid in door.kept_by if fid in content.act.people]
    who = f"{' or '.join(keepers)} keeps it and must stand within {KEEPER_NEAR} squares of it or of a hero"
    key = (content.items.get(door.key) or {}).get("name", door.key) if door.key else ""
    if keepers and key:
        return f"Nobody here can open {door.name}: {who}, or a hero must carry the {key}."
    if key:
        return f"Nobody here can open {door.name}: a hero must carry the {key}."
    return f"Nobody here can open {door.name}: {who}."


def _upper(name: str) -> str:
    return f"{name[:1].upper()}{name[1:]}"


def unlock(game: Game, zone: Zone, door: Door) -> None:
    key = key_of(zone.id, door)
    if key not in game.doors_unlocked:
        game.doors_unlocked.append(key)
    add_open(game, zone.id, door.cells)


def unlock_on_the_way(game: Game, zone: Zone, me: Figure, steps) -> None:
    for door in zone.doors:
        if opens_for(door, me) and not unlocked(game, zone.id, door) and any(c in door.cells for c in steps):
            unlock(game, zone, door)
