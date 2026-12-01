"""The squares of a cone and a cube that start at the caster (docs/heroes.md section 8), by the SRD 5.2.1. Pure.

    cells(kind, size, origin, toward) -> [cell]    the squares the shape covers, never the origin; [] aimed at itself

A cone is as wide as it is long: every square within `size` of the origin whose centre is inside the cone about the
line from the origin to `toward` (with v = c - origin, d = toward - origin: dot(v, d) > 0 and 2 * |cross(v, d)| <=
dot(v, d)). Aimed straight at size 3 it is 7 squares, along a diagonal 9.

A cube snaps its direction to one of eight. Straight: the `size` columns in front of the caster, as wide as long and
centred on the caster's row (the caster beside the middle of its near face). Diagonal: the block that touches the
caster's corner. At size 3 every square within 3 of the caster is inside the cube aimed at it.
"""

from game.rules.grid import Cell, distance


def cells(kind: str, size: int, origin: Cell, toward: Cell) -> list[Cell]:
    if toward == origin:
        return []
    if kind == "cone":
        return _cone(size, origin, toward)
    if kind == "cube":
        return _cube(size, origin, toward)
    raise ValueError(f"no shape called {kind!r}")


def _cone(size: int, origin: Cell, toward: Cell) -> list[Cell]:
    dx, dy = toward[0] - origin[0], toward[1] - origin[1]
    out = []
    for y in range(origin[1] - size, origin[1] + size + 1):
        for x in range(origin[0] - size, origin[0] + size + 1):
            vx, vy = x - origin[0], y - origin[1]
            dot = vx * dx + vy * dy
            cross = vx * dy - vy * dx
            if dot > 0 and 2 * abs(cross) <= dot and distance(origin, (x, y)) <= size:
                out.append((x, y))
    return out


def _sign(n: int) -> int:
    return (n > 0) - (n < 0)


def _snap(dx: int, dy: int) -> tuple[int, int]:
    """One of the eight directions: a step that is at least half the other counts."""
    sx = _sign(dx) if 2 * abs(dx) >= abs(dy) else 0
    sy = _sign(dy) if 2 * abs(dy) >= abs(dx) else 0
    return sx, sy


def _span(step: int, size: int) -> list[int]:
    """The offsets the cube covers along one axis: in front (1..size) or centred on the caster's own line."""
    if step:
        return [step * n for n in range(1, size + 1)]
    low = -(size // 2)
    return list(range(low, low + size))


def _cube(size: int, origin: Cell, toward: Cell) -> list[Cell]:
    sx, sy = _snap(toward[0] - origin[0], toward[1] - origin[1])
    xs, ys = _span(sx, size), _span(sy, size)
    return [(origin[0] + x, origin[1] + y) for y in ys for x in xs]
