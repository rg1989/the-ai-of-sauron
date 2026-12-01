"""The walk search: the cheapest way from a square to every square a budget reaches, and the route to one.

Ported from the old dm/rules/pathing.py (Dijkstra). A step goes to any of the 8 neighbours and costs 1, a diagonal
too (every square is 5 ft); a step into rough ground costs 2. A diagonal never cuts the corner of a square that
cannot be walked (both squares beside it must be walkable). Foes' squares and `closed` squares (locked doors)
cannot be entered. Of two ways that cost the same, the one with fewer diagonal steps wins, so routes run straight.
Who may END where (a friend may be passed, never stood on) is game/rules/walk.py's to decide. A zone never changes
in play, so the steps out of each of its squares (walkable, corner clear) are worked out once and kept (STEPS_KEPT
zones); a search then checks only the foes and the `closed` squares (tests/rules/test_path_same.py).
"""

import heapq
import threading

from game.content.model import Zone

Cell = tuple[int, int]
NEIGHBOURS = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
FAR = 10_000  # a budget that crosses any map: tells "too far for now" from "no way at all"


DIAG_SPAN = 1 << 24  # more diagonal steps than any route can take
STEPS_KEPT = 32  # zones whose steps are kept (the content's zones, and the tests' small boards)
_steps_lock = threading.Lock()
_steps: dict[int, tuple[Zone, dict]] = {}  # id(zone) -> (the zone, {square: its steps})


def _steps_from(zone: Zone, cell: Cell) -> tuple:
    """Each step out of `cell` onto a walkable square, in NEIGHBOURS order: (square, cost, diagonal, the two
    squares beside a diagonal step, which must stay open)."""
    x, y = cell
    found = []
    for dx, dy in NEIGHBOURS:
        nxt = (x + dx, y + dy)
        if not zone.walkable(nxt):
            continue
        corners = ((x + dx, y), (x, y + dy)) if dx and dy else ()
        if not all(zone.walkable(c) for c in corners):
            continue
        found.append((nxt, 2 if zone.rough(nxt) else 1, 1 if corners else 0, corners))
    return tuple(found)


def _steps_of(zone: Zone) -> dict:
    with _steps_lock:
        kept = _steps.get(id(zone))
        if kept is not None and kept[0] is zone:
            return kept[1]
    table = {(x, y): _steps_from(zone, (x, y)) for y in range(zone.height) for x in range(zone.width)}
    with _steps_lock:
        if len(_steps) >= STEPS_KEPT:
            _steps.pop(next(iter(_steps)))
        _steps[id(zone)] = (zone, table)
    return table


def search(
    zone: Zone,
    start: Cell,
    budget: int,
    foes: frozenset = frozenset(),
    closed: frozenset = frozenset(),
) -> tuple[dict, dict]:
    """({square: cost}, {square: the square it is entered from}) for every square reachable from `start` within
    `budget`. The start is in the costs (0) and need not be walkable: a figure under a set can walk out."""
    table = _steps_of(zone)
    stop = foes | closed
    # (cost, diagonal steps) as one number, so the comparisons are quick: the cost first, then fewer diagonals
    best: dict[Cell, int] = {start: 0}
    came: dict[Cell, Cell] = {}
    heap = [(0, start[0], start[1])]
    pop, push, seen = heapq.heappop, heapq.heappush, best.get
    too_far = (budget + 1) * DIAG_SPAN
    while heap:
        key, x, y = pop(heap)
        here = (x, y)
        if key > best[here]:
            continue
        steps = table.get(here)
        if steps is None:  # a start off the map
            steps = _steps_from(zone, here)
        for nxt, cost, slant, corners in steps:
            if nxt in stop or (closed and corners and (corners[0] in closed or corners[1] in closed)):
                continue  # a foe's or a closed square, or squeezing past a closed one
            nkey = key + cost * DIAG_SPAN + slant
            if nkey < too_far and nkey < seen(nxt, too_far):
                best[nxt] = nkey
                came[nxt] = here
                push(heap, (nkey, nxt[0], nxt[1]))
    return {cell: key // DIAG_SPAN for cell, key in best.items()}, came


def route(came: dict, start: Cell, goal: Cell) -> list[Cell] | None:
    """The squares from start to goal, both included, or None when the search did not reach the goal."""
    if goal == start:
        return [start]
    if goal not in came:
        return None
    steps = [goal]
    while steps[-1] != start:
        steps.append(came[steps[-1]])
    steps.reverse()
    return steps
