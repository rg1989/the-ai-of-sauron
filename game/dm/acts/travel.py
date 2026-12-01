"""travel {exit}: the whole party goes through a named exit (its label or its cell): every hero on the zone and
every follower. A hero of the party stands within REACH squares of it; not in a fight. It ends the steps.
"""

from game.dm.acts.base import Act, Ctx, Field, named
from game.rules.grid import distance, parse_cell
from game.table.refusal import Refused

REACH = 2
FIELDS = (Field("exit", "an exit's name or cell"),)
DOC = "the party, by an exit a player named; not in a fight."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    if stage.game.fight is not None:
        raise Refused("Not while a fight is on.")
    cells = exit_cells(stage, str(fields["exit"]))
    heroes = [f for f in stage.game.here() if f.side == "hero"]
    near = [c for c in cells if any(distance(h.cell, c) <= REACH for h in heroes)]
    if not near:
        label = stage.content.zones[stage.game.zone].exits[cells[0]].label
        raise Refused(f"Nobody of the party stands at {label}: walk there first.")
    stage.travel(near[0])
    ctx.travelled = True
    ctx.stop = True


def exit_cells(stage, wanted: str) -> list[tuple[int, int]]:
    """The cells of the exit a name or a cell means (a wide exit has several), or Refused listing the exits."""
    exits = stage.content.zones[stage.game.zone].exits
    try:
        cell = parse_cell(wanted)
    except ValueError:
        cell = None
    if cell in exits:
        return [cell]
    labels = sorted({way.label for way in exits.values()})
    meant = named(wanted, labels)
    if len(meant) > 1:
        raise Refused(f"'{wanted}' fits several ways out: {'; '.join(meant)}. Say which.")
    if not meant:
        raise Refused(f"There is no way out called {wanted} here: the exits are {'; '.join(labels)}.")
    return [c for c, way in exits.items() if way.label == meant[0]]


ACT = Act("travel", FIELDS, DOC, apply)
