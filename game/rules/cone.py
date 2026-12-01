"""The cone in front of a figure (docs/sight-and-sneak.md section 1): the squares whose centre lies at most half
the cone's width from the way it faces.

    bearing(eye, cell) -> degrees            0 north (y up the screen), 90 east, 180 south
    in_cone(eye, facing, cone, cell) -> bool

A figure's own square is never in front of it; a cone of 360 degrees or more takes every other square.
"""

import math

Cell = tuple[int, int]

FULL = 360
SLACK = 1e-6  # a square exactly on the cone's edge is in it


def bearing(eye: Cell, cell: Cell) -> float:
    dx, dy = cell[0] - eye[0], cell[1] - eye[1]
    return math.degrees(math.atan2(dx, -dy)) % FULL


def in_cone(eye: Cell, facing: int, cone: int, cell: Cell) -> bool:
    if cell == eye:
        return False
    if cone >= FULL:
        return True
    off = abs((bearing(eye, cell) - facing + 180) % FULL - 180)
    return off <= cone / 2 + SLACK
