"""The party goes through an exit together: every hero on the party's zone and every figure that follows the party.

The old project moved only the heroes of the same owner (a two-player party split at the old well). Here travel is
a party action. They arrive on the free squares nearest the way back (the exit of the other zone that leads here,
else the exit's own `arrive` cell), the nearest by path first, never on an exit or under a set piece.
Not in a fight; not through a closed exit; not into a zone the act has not opened. A new zone is watched afresh:
every group forgets it noticed the party (a thief that fled down the well attacks there again, docs/SPEC.md 8a).
"""

from game.content.model import Content, Exit, Zone
from game.rules import doors
from game.rules.grid import parse_cell
from game.rules.walk import free_spots
from game.state.model import Figure, Game

Cell = tuple[int, int]


def party_travel(game: Game, content: Content, exit_cell):
    """Take the party through the exit at `exit_cell` (a cell or a cell name) of the party's zone. Moves them,
    sets game.zone, and returns [(figure id, cell)] in the order they were placed; or a reason."""
    if game.fight is not None:
        return "Not while a fight is on."
    here = content.zones[game.zone]
    cell = parse_cell(exit_cell) if isinstance(exit_cell, str) else tuple(exit_cell)
    way = here.exits.get(cell)
    why = _why_not(game, content, way)
    if why:
        return why
    dest = content.zones[way.zone]
    back = _way_back(dest, game.zone, way)
    if back is None:
        return f"There is no way into {dest.name}: it has no way back, arrive cell or hero spawn."
    movers = _party(game)
    spots = free_spots(game, dest, back)
    if len(spots) < len(movers):
        return f"There is no room for the party in {dest.name}."
    placed = []
    for fig, spot in zip(movers, spots, strict=False):
        fig.zone, fig.cell = dest.id, spot
        placed.append((fig.id, spot))
    doors.switch_zone(game, dest.id)
    game.zone = dest.id
    game.noticed = []
    game.rested = False  # the road counts as time: a long rest may be taken again
    return placed


def _why_not(game: Game, content: Content, way: Exit | None) -> str | None:
    if way is None:
        return "There is no way out there."
    if way.closed:
        return way.closed
    if way.zone not in game.zones_open or way.zone not in content.zones:
        return f"The way to {way.label} is not open yet."
    return None


def _way_back(dest: Zone, from_zone: str, way: Exit) -> Cell | None:
    """The square of the other zone the party arrives by: its exit back here, else the exit's arrive cell, else
    the first hero spawn; None when it has none (a content error, refused: never its top-left square)."""
    for cell, back in dest.exits.items():
        if back.zone == from_zone:
            return cell
    if way.arrive is not None:
        return way.arrive
    if dest.spawns:
        return tuple(dest.spawns[0])
    return None


def _party(game: Game) -> list[Figure]:
    """Every hero on the party's zone (by seat), then every figure there that follows the party."""
    here = [f for f in game.figures.values() if f.zone == game.zone and f.status == "here"]
    heroes = sorted((f for f in here if f.side == "hero"), key=lambda f: (f.seat is None, f.seat or 0, f.id))
    followers = [f for f in here if f.side != "hero" and f.follows == "party"]
    return heroes + followers
