"""Enemies see you (docs/SPEC.md section 8a): who keeps watch, whom they see, and where a hero's walk stops.

Every hostile (a standing foe on the party's zone whose group has not noticed the party yet) notices a hero by the
one rule of game/rules/notice_rule.py: its cone out to its `sight`, its hearing ring, the near half of the cone for
a sneaking hero, always a clear line. A hero walking outside a fight stops on the first square of its route where
such a hostile notices it and that a walk may end on; the caller then starts the fight (or lets the group talk
first). A figure's watch is its group, or its own id when it has none.

    key_of(fig) -> str | None                  the watch it belongs to (None: a neutral without a group)
    members_of(game, key) -> [figures]         the standing figures of that watch on the party's zone
    seers(game, content, cell, watch=None, sneaking=False) -> [figures]
                                               the hostiles that notice a hero on that square now
    who_sees(game, content) -> [figures]       the hostiles that see a standing hero now
    stop_at(game, zone, me, steps) -> steps    the route cut at the first square a hostile sees (or whole)
"""

from game.content.model import Content, Zone
from game.rules import sight
from game.rules.board import end_test, in_zone, open_doors, standing
from game.rules.notice_rule import notices
from game.state.model import Figure, Game

Cell = tuple[int, int]


def key_of(fig: Figure) -> str | None:
    if fig.group:
        return fig.group
    return fig.id if fig.side == "foe" else None


def members_of(game: Game, key: str) -> list[Figure]:
    return [f for f in in_zone(game, game.zone) if standing(f) and key_of(f) == key]


def watching(game: Game) -> list[Figure]:
    """The hostiles on watch: standing foes on the party's zone whose watch has not noticed the party."""
    here = in_zone(game, game.zone)
    return [f for f in here if f.side == "foe" and standing(f) and key_of(f) not in game.noticed]


def sees(zone: Zone, fig: Figure, cell: Cell, doors, sneaking: bool = False) -> bool:
    """`fig` notices a hero on `cell` (game/rules/notice_rule.py)."""
    return notices(zone, fig, cell, doors, sneaking)


def seers(game: Game, content: Content, cell: Cell, watch=None, sneaking: bool = False) -> list[Figure]:
    zone = content.zones[game.zone]
    doors = open_doors(game)
    found = watch if watch is not None else watching(game)
    return [f for f in found if sees(zone, f, cell, doors, sneaking)]


def who_sees(game: Game, content: Content) -> list[Figure]:
    heroes = [f for f in in_zone(game, game.zone) if f.side == "hero" and standing(f)]
    found = []
    for hero in heroes:
        found += [f for f in seers(game, content, hero.cell, sneaking=hero.sneaking) if f not in found]
    return found


def stop_at(game: Game, content: Content, me: Figure, steps: list[Cell]) -> list[Cell]:
    """A hero's walk outside a fight ends on the first square of `steps` (after its start) where a hostile on watch
    notices it (as it walks: sneaking or not) and that a walk may end on; the whole route when none does. A hostile
    that notices it at the start already stops nothing (the notice that follows the walk decides)."""
    if me.side != "hero" or game.fight is not None or len(steps) < 2:
        return steps
    zone = content.zones[game.zone]
    doors = set(open_doors(game))
    quiet = me.sneaking
    watch = [f for f in watching(game) if not sees(zone, f, steps[0], frozenset(doors), quiet)]  # noticed already
    if not watch:
        return steps
    ok = end_test(game, zone, me.id)
    for i, cell in enumerate(steps[1:], start=1):
        doors |= {c for d in zone.doors if cell in d.cells for c in d.cells}  # a door it walks through opens
        if ok(cell) and any(sees(zone, f, cell, frozenset(doors), quiet) for f in watch):
            return steps[: i + 1]
    return steps


def spot_at(game: Game, content: Content, me: Figure, steps: list[Cell]) -> list[Cell]:
    """A hero's walk outside a fight ends on the first square of `steps` (after its start) from which the hero sees a
    hostile on watch that the party did not see when the walk began, and that a walk may end on (owner, 2026-11-22:
    "I might walk into a trap and only see it when I reach it"); the whole route when none comes into sight."""
    if me.side != "hero" or game.fight is not None or len(steps) < 2:
        return steps
    zone = content.zones[game.zone]
    shown = sight.in_sight(game, content)
    hidden = [f for f in watching(game) if f.id not in shown and not _looks_harmless(content, f)]
    if not hidden:
        return steps
    doors = set(open_doors(game))
    ok = end_test(game, zone, me.id)
    for i, cell in enumerate(steps[1:], start=1):
        doors |= {c for d in zone.doors if cell in d.cells for c in d.cells}  # a door it walks through opens
        if ok(cell) and any(_spots(zone, cell, f.cell, frozenset(doors)) for f in hidden):
            return steps[: i + 1]
    return steps


def _looks_harmless(content: Content, fig: Figure) -> bool:
    """A creature with False Appearance (a mimic as a pie) looks like a thing: spotting it stops nobody."""
    traits = (content.kinds.get(fig.kind) or {}).get("traits") or []
    return "false appearance" in traits


def _spots(zone: Zone, eye: Cell, target: Cell, doors: frozenset) -> bool:
    """From `eye` the hero sees `target`: within the zone's light, or lit by a lamp and in a clear line."""
    return sight.sees(zone, eye, target, zone.light, doors) or target in sight.lit_seen(zone, (eye,), doors)
