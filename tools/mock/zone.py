"""The real zone files, read for the mock: cell names, walkable squares, a shortest path, the exits.

A cell name is the column letters then the row number: A1 is (0, 0), AA1 is (26, 0) (docs/contracts.md).
"""

import json
from collections import deque
from pathlib import Path

BLOCKING = set("#TwKHPYWxot$AB|")
STEPS = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]


def cell_of(name: str) -> tuple[int, int]:
    letters = "".join(ch for ch in name if ch.isalpha())
    digits = "".join(ch for ch in name if ch.isdigit())
    column = 0
    for ch in letters.upper():
        column = column * 26 + (ord(ch) - ord("A") + 1)
    return column - 1, int(digits) - 1


def load_zone(root: Path, zone_id: str) -> dict:
    path = root / "content" / "worlds" / "dappled-downs" / "zones" / f"{zone_id}.json"
    return json.loads(path.read_text())


def inside(zone: dict, cell: tuple[int, int]) -> bool:
    x, y = cell
    return 0 <= x < zone["width"] and 0 <= y < zone["height"]


def walkable(zone: dict, cell: tuple[int, int]) -> bool:
    if not inside(zone, cell):
        return False
    x, y = cell
    row = zone["rows"][y]
    return x < len(row) and row[x] not in BLOCKING


def _neighbours(zone: dict, cell: tuple[int, int], taken: set):
    for dx, dy in STEPS:
        step = (cell[0] + dx, cell[1] + dy)
        if walkable(zone, step) and step not in taken:
            yield step


def _walk_back(came: dict, goal: tuple[int, int]) -> list[list[int]]:
    path = []
    cell = goal
    while cell is not None:
        path.append([cell[0], cell[1]])
        cell = came[cell]
    return list(reversed(path))


def find_path(zone: dict, start, goal, taken: set) -> list[list[int]] | None:
    """The shortest path from start to goal, both included; None when there is none."""
    start, goal = tuple(start), tuple(goal)
    came = {start: None}
    todo = deque([start])
    while todo:
        cell = todo.popleft()
        if cell == goal:
            return _walk_back(came, goal)
        for step in _neighbours(zone, cell, taken):
            if step not in came:
                came[step] = cell
                todo.append(step)
    return None


def exits_of(zone: dict, zones_open: list[str]) -> list[dict]:
    exits = []
    for name, exit_ in zone.get("exits", {}).items():
        target = exit_.get("zone") or exit_.get("map")
        entry = {"cell": list(cell_of(name)), "to": exit_["to"], "zone": target, "open": target in zones_open}
        if not entry["open"]:
            entry["why"] = f"{exit_['to']} is not open yet."
        exits.append(entry)
    return exits


def free_beside(zone: dict, cell, taken: set, count: int) -> list[list[int]]:
    """Free walkable squares near a cell (for a party arriving), nearest first."""
    found = []
    seen = {tuple(cell)}
    todo = deque([tuple(cell)])
    while todo and len(found) < count:
        here = todo.popleft()
        for step in _neighbours(zone, here, set()):
            if step in seen:
                continue
            seen.add(step)
            todo.append(step)
            if step not in taken:
                found.append([step[0], step[1]])
    return found[:count]
