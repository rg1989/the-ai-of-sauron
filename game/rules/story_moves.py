"""The story moves a person (docs/notes/crypt-fixes.md, piece 3): a person of an act may say
`"moves": [{"when": {"quest": "<id>"}, "zone": "<zone>", "cell": "<cell>"}]`. Once a move's rule holds (the moments
quests finish: game/table/jobs.py settle) the figure goes there, once (Game.moved keeps "<person>:<n>"). A figure
already standing in that zone is not moved again (it got there another way: a flee); one gone for good, or
following the party, stays where it is. Pure rules: the stagehand plays them (game/table/stage_story_moves.py).

    due(game, content) -> [(person id, key, move)]     the moves whose rule holds and that were not made
    way_out(game, content, fig, to_zone) -> (path, exit) | None   the walk to the nearest way out of its zone
                                                    (one into `to_zone` first): the path ends beside the exit
    arrive(game, content, fig, move) -> cell | None the figure stands on the free square nearest the move's cell
"""

from game.content.model import Content
from game.rules import quests
from game.rules.board import locked_cells
from game.rules.walk import best_end, free_spots
from game.state.model import Figure, Game


def due(game: Game, content: Content) -> list[tuple[str, str, dict]]:
    out = []
    for person in content.act.people.values():
        for n, move in enumerate(person.moves):
            key = f"{person.id}:{n}"
            if key not in game.moved and quests.progress(game, move["when"]):
                out.append((person.id, key, move))
    return out


def movable(fig: Figure | None, move: dict) -> bool:
    """A figure the move takes: here, not following the party, not standing in the move's zone already."""
    if fig is None or fig.status != "here" or fig.follows == "party":
        return False
    return fig.zone != move["zone"]


def way_out(game: Game, content: Content, fig: Figure, to_zone: str):
    """(path, exit cell) of the walk out of its zone by the nearest way out, one that leads to `to_zone` first, an
    open one before a closed one; None when it can reach none."""
    zone = content.zones[fig.zone]
    shut = locked_cells(game, zone, fig)
    found = []
    for cell, way in zone.exits.items():
        walked = best_end(game, zone, fig, cell, shut)
        if walked:
            path, cost = walked
            found.append(((way.zone != to_zone, bool(way.closed), cost, cell[1], cell[0]), path, cell))
    if not found:
        return None
    _, path, cell = min(found, key=lambda entry: entry[0])
    return path, cell


def arrive(game: Game, content: Content, fig: Figure, move: dict):
    """Put the figure on the free square nearest the move's cell in its zone; None (it stays) when none is free."""
    dest = content.zones.get(move["zone"])
    spots = free_spots(game, dest, tuple(move["cell"]), ignore=(fig.id,)) if dest else []
    if not spots:
        return None
    fig.zone, fig.cell = dest.id, spots[0]
    return fig.cell
