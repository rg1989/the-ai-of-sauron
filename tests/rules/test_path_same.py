"""The walk search gives the same costs and the same routes after it was made quicker (the zone's steps are worked
out once, game/rules/path.py). The reference below is the search as it was first written, kept as the oracle.
"""

import heapq

from game.rules import path
from game.rules.board import locked_cells
from game.rules.grid import parse_cell
from tests.rules.boards import zone
from tests.table.real_world import real_content, real_game


def reference(zone_, start, budget, foes=frozenset(), closed=frozenset()):
    def open_(cell):
        return zone_.walkable(cell) and cell not in closed

    def corner_clear(x, y, dx, dy):
        return not (dx and dy) or (open_((x + dx, y)) and open_((x, y + dy)))

    best = {start: (0, 0)}
    came = {}
    heap = [(0, 0, start[0], start[1])]
    while heap:
        d, diag, x, y = heapq.heappop(heap)
        if (d, diag) > best[(x, y)]:
            continue
        for dx, dy in path.NEIGHBOURS:
            nxt = (x + dx, y + dy)
            if not open_(nxt) or nxt in foes or not corner_clear(x, y, dx, dy):
                continue
            nd = d + (2 if zone_.rough(nxt) else 1)
            ndiag = diag + (1 if dx and dy else 0)
            if nd <= budget and (nd, ndiag) < best.get(nxt, (budget + 1, 0)):
                best[nxt] = (nd, ndiag)
                came[nxt] = (x, y)
                heapq.heappush(heap, (nd, ndiag, nxt[0], nxt[1]))
    return {cell: d for cell, (d, _) in best.items()}, came


def same(zone_, start, budget, foes=frozenset(), closed=frozenset()):
    assert path.search(zone_, start, budget, foes, closed) == reference(zone_, start, budget, foes, closed)


def test_the_whole_of_thimblewick_is_searched_as_before():
    content = real_content()
    town = content.zones["thimblewick"]
    locked = locked_cells(real_game(), town)
    foes = frozenset({parse_cell("K23"), parse_cell("M24")})
    for start in ("I11", "K18", "K19", "J24", "I24", "AB30"):
        same(town, parse_cell(start), path.FAR, foes, locked)
        same(town, parse_cell(start), 7, foes, locked)
        same(town, parse_cell(start), 12)


def test_the_underburrow_is_searched_as_before():
    below = real_content().zones["underburrow"]
    for y in range(0, below.height, 5):
        for x in range(0, below.width, 7):
            same(below, (x, y), path.FAR)
            same(below, (x, y), 6, frozenset({(x + 1, y)}), frozenset({(x, y + 1)}))


def test_a_start_that_cannot_be_walked_and_a_closed_corner_are_searched_as_before():
    board = zone(["..#..", ".~...", "..#..", "....."], blocked=("D2",))
    for start in ((2, 0), (0, 0), (4, 3)):
        same(board, start, path.FAR)
        same(board, start, 3, closed=frozenset({(1, 0), (3, 2)}))
