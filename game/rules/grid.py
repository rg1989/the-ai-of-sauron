"""Squares: their names, distance, adjacency, the facing of a step, and sight lines.

Ported from the old dm/rules/maps.py (cell names) and dm/rules/fog.py (the Bresenham line). A cell is (x, y),
0-based; its name is the column letters then the row number: A1 is (0, 0), AA1 is (26, 0), J26 is (9, 25).
"""

import math
import re

from game.content.model import Zone

Cell = tuple[int, int]

_CELL = re.compile(r"\s*([A-Za-z]{1,2})(\d{1,3})\s*")


def column_name(x: int) -> str:
    """A for 0, Z for 25, then AA, AB..."""
    n, out = x + 1, ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


def cell_name(cell: Cell) -> str:
    x, y = cell
    return f"{column_name(x)}{y + 1}"


def parse_cell(name: str) -> Cell:
    """(x, y) for a cell name such as "J26" (any case). Anything else raises ValueError."""
    found = _CELL.fullmatch(str(name))
    if not found or int(found.group(2)) < 1:
        raise ValueError(f"not a cell: {name!r}")
    x = 0
    for letter in found.group(1).upper():
        x = x * 26 + ord(letter) - 64
    return x - 1, int(found.group(2)) - 1


def distance(a: Cell, b: Cell) -> int:
    """Squares between two cells, a diagonal counting 1 (Chebyshev)."""
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def adjacent(a: Cell, b: Cell) -> bool:
    """The two squares touch, 8 ways."""
    return distance(a, b) == 1


def facing(a: Cell, b: Cell) -> int:
    """The degrees a figure faces stepping from a toward b: 0 north (y up the screen), 90 east, 180 south."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    degrees = math.degrees(math.atan2(dx, -dy))
    return int(round(degrees / 45) * 45) % 360


def line(a: Cell, b: Cell) -> list[Cell]:
    """The squares on the straight line from a to b, both ends included (Bresenham)."""
    (x, y), (x1, y1) = a, b
    dx, dy = abs(x1 - x), -abs(y1 - y)
    sx = 1 if x < x1 else -1
    sy = 1 if y < y1 else -1
    err = dx + dy
    out = [(x, y)]
    while (x, y) != (x1, y1):
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x += sx
        if e2 <= dx:
            err += dx
            y += sy
        out.append((x, y))
    return out


def line_of_sight(zone: Zone, a: Cell, b: Cell, open_doors=frozenset()) -> bool:
    """Nothing that blocks sight stands strictly between a and b (walls, trees, closed doors, tall sets), and the
    line never slips through a corner where two blocking squares touch (a wall that steps diagonally is shut; a
    blocking square at the end is seen from that corner, as a room's own corner is).
    The end squares never block: a figure in a doorway sees out, and a wall in view is seen."""
    doors = frozenset(open_doors)
    steps = line(a, b)
    if any(zone.blocks_sight(cell, doors) for cell in steps[1:-1]):
        return False
    pairs = list(zip(steps, steps[1:], strict=False))
    if pairs and zone.blocks_sight(b, doors):
        pairs = pairs[:-1]  # the corner of a room is seen from inside it: its own walls meet there
    for (x0, y0), (x1, y1) in pairs:
        if x0 != x1 and y0 != y1 and zone.blocks_sight((x1, y0), doors) and zone.blocks_sight((x0, y1), doors):
            return False
    return True
