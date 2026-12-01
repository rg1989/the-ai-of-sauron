"""Where an activity of a figure's life happens (docs/decisions.md section 2): `at` names a cell, a cell name or
a named place of the zone (its areas, objects, doors, buildings and sets, as the DM's BOARD names them).

    place_cell(zone, at) -> (x, y) | reason     the reason is a sentence for the content check
"""

from game.dm.acts.base import named
from game.dm.board_text import named_places
from game.rules.grid import parse_cell


def place_cell(zone, at):
    if isinstance(at, list | tuple) and len(at) == 2:
        return _on_map(zone, (int(at[0]), int(at[1])), at)
    if not isinstance(at, str) or not at.strip():
        return f"{at!r} is not a place"
    try:
        return _on_map(zone, parse_cell(at), at)
    except ValueError:
        pass
    places = named_places(zone)
    names = named(at, [name for name, _ in places])
    if len(names) == 1:
        return next(cell for name, cell in places if name == names[0])
    if names:
        return f"'{at}' fits several places of {zone.id}: {'; '.join(names[:4])}"
    return f"there is no place called '{at}' in {zone.id}"


def _on_map(zone, cell, at):
    return cell if zone.on_map(cell) else f"{at} is off the map of {zone.id}"
