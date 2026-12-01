"""The act's people speak first, everywhere (owner, 2026-11-23: "Nobody starts to talk with me ... it should be like
that across the whole campaign"). After a hero's walk, outside a fight, the people that hero now meets who have
never spoken are greeted once a game (Game.greeted): everyone in sight in the roofed building the hero stands in,
else those in sight within MEET squares. Never a foe, one with no voice, one who follows the party, or one a
cutscene still to come walks on (its `stage`: the lord before "The lord at the door"). One who has spoken in the
story log counts as greeted.

    due(game, content, hero) -> bool                                            someone to greet now
    meets(game, content, hero) -> (place name or "", [person names]) | None     marks them greeted
"""

from game.content.model import Content
from game.dm.board_text import area_places
from game.rules import sight
from game.rules.grid import distance
from game.state.model import Figure, Game
from game.table.triggers import MEET


def due(game: Game, content: Content, hero: str) -> bool:
    return _met(game, content, hero) is not None


def meets(game: Game, content: Content, hero: str) -> tuple[str, list[str]] | None:
    found = _met(game, content, hero)
    if found is None:
        return None
    place, met = found
    game.greeted += [f.id for f in met]
    return place, [f.name for f in met]


def _met(game: Game, content: Content, hero: str) -> tuple[str, list[Figure]] | None:
    figure = game.figures.get(hero)
    zone = content.zones.get(game.zone)
    if game.fight is not None or figure is None or zone is None:
        return None
    building = next((b for b in zone.buildings if b.roofed and figure.cell in b.cells), None)
    met = [f for f in game.here() if _greets(game, content, f)]
    if building is not None:
        met = [f for f in met if f.cell in building.cells]
    else:
        met = [f for f in met if distance(f.cell, figure.cell) <= MEET]
    if met:  # sight only when someone is near: this runs after every walk
        shown = sight.in_sight(game, content)
        met = [f for f in met if f.id in shown]
    if not met:
        return None
    return (_name(zone, building) if building else ""), met


def _greets(game: Game, content: Content, f: Figure) -> bool:
    person = content.act.people.get(f.id)
    if person is None or f.side in ("hero", "foe") or f.status != "here" or f.follows == "party":
        return False
    if f.id in game.greeted or getattr(person, "voice_of", "") == "none":
        return False
    if any(line.by == f.id for line in game.log):
        return False  # met before (an old save, or the DM had them speak first)
    staged = {s["who"] for c in content.act.cutscenes if c.id not in game.played for s in c.stage}
    return f.id not in staged


def _name(zone, building) -> str:
    """The zone's place inside the building ("The Last Lantern"), else the building's own name."""
    return next((name for name, cell in area_places(zone) if cell in building.cells), building.name)
