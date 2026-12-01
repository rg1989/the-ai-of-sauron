"""Does this figure notice a hero standing on that square? The one rule every use asks (docs/sight-and-sneak.md
section 1): the notice after a walk (game/rules/notice.py), where a walk stops (game/rules/watch.py), Hide's "a foe
can see you" (game/rules/hide.py), the opening blow (game/rules/opening.py) and what a figure watches
(game/rules/watch_area.py).

    notices(zone, fig, cell, doors, sneaking=False) -> bool
    near(sight) -> squares                    the near half of a sight: what notices a sneaking hero

Always a clear line (game/rules/grid.py line_of_sight; an open door lets it through), and then:
- a hero walking normally: the square is in the figure's cone (game/rules/cone.py) within its `sight`, or within
  HEARING squares all round;
- a hero sneaking: the square is in the cone within near(sight); nothing is heard;
- either way, a figure with blindsight notices all round within its blindsight, never past its `sight` (a gelatinous
  cube's 12 squares would notice the party far out of the party's own sight: docs/notes/sight-and-sneak-server.md).
Distances are as the crow flies (game/rules/sight.py within), as the board draws them.
"""

import math

from game.content.model import Zone
from game.rules.cone import in_cone
from game.rules.grid import line_of_sight
from game.rules.sight import within
from game.state.model import Figure

Cell = tuple[int, int]

HEARING = 2  # squares all round in which a hero walking normally is heard


def near(sight: int) -> int:
    return math.ceil(sight / 2)


def notices(zone: Zone, fig: Figure, cell: Cell, doors=frozenset(), sneaking: bool = False) -> bool:
    if cell == fig.cell or not _in_reach(fig, cell, sneaking):
        return False
    return line_of_sight(zone, fig.cell, cell, doors)


def _in_reach(fig: Figure, cell: Cell, sneaking: bool) -> bool:
    """The rule without the line: blindsight, hearing, or the cone out to the sight (or its near half)."""
    eye = fig.cell
    if fig.blindsight and within(eye, cell, min(fig.blindsight, fig.sight)):
        return True
    if not sneaking and within(eye, cell, HEARING):
        return True
    reach = near(fig.sight) if sneaking else fig.sight
    return within(eye, cell, reach) and in_cone(eye, fig.facing, fig.cone, cell)
