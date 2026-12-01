"""Walking: a figure walks a real path to a square, a figure or as near as it can get; followers keep up.

Ported from the old battle.plan/why_not and zones.stop_free/lead. A goal nobody can stand on (a figure, a wall, a
set piece, a way out) means the free square nearest it: beside it when such a square can be reached at all, else
the next ring out (at most NEAR_GOAL away), the shortest walk among those as near. That square is chosen before the
budget is looked at: a walk whose end costs more than the budget is refused by the goal's name ("Nib is out of
reach."), never cut short, except by a hostile: a hero's walk outside a fight stops on the first square a hostile
sees, or the first from which the hero sees a hostile it did not see when it set out (game/rules/watch.py). A
walk never ends on an exit square or under a set piece. Unlocked doors on the way
open; a locked door that stands shut refuses by its name, but the bearer of its key walks through and unlocks it
(game/rules/doors.py). Outside a fight a walk may cover FREE_REACH squares; in a fight the caller gives the movement
left (game/rules/fight.py step).
"""

from game.content.model import Content, Zone
from game.rules import doors, watch
from game.rules.board import doors_on, end_test, foe_squares, in_zone, locked_cells, no_stop, open_on_the_way
from game.rules.grid import cell_name, distance, facing, parse_cell
from game.rules.path import FAR, route, search
from game.state.model import Figure, Game

Cell = tuple[int, int]

FREE_REACH = 40  # squares a walk outside a fight may cover
NEAR_GOAL = 3  # a goal nobody can stand on: the walk ends beside it, or (all taken) at most this far from it
FOLLOW_NEAR = 2  # a follower that walks stops within this many squares of the hero who walked
FOLLOW_FAR = 3  # a follower stays where it stands until the hero is farther than this: a loose leash


def walk(game: Game, content: Content, figure_id: str, goal, budget: int = FREE_REACH, apply: bool = True):
    """Walk `figure_id` toward `goal` (a cell, a cell name, or a figure id on its zone) within `budget`.
    Moves it, turns it to face its last step and opens the doors on the way (when `apply` is True). Returns
    (path, cost), the path from its square to where it stops, both included; or a reason a player can read."""
    me = game.figures.get(figure_id)
    if me is None or me.status != "here":
        return f"{figure_id} is not on the board."
    zone = content.zones[me.zone]
    found = goal_of(game, me, goal)
    if isinstance(found, str):
        return found
    cell, label = found
    if not zone.on_map(cell):
        return "That is off the map."
    if cell == me.cell:
        return "You are already there."
    found = plan(game, zone, me, cell, budget, label)
    if isinstance(found, str):
        return found
    seen = watch.stop_at(game, content, me, found[0])  # a hostile sees the hero: the walk stops there
    spotted = watch.spot_at(game, content, me, found[0])  # or the hero first sees a hostile: it stops there
    steps = min(seen, spotted, key=len)
    if len(steps) < len(found[0]):
        found = (steps, cost_of(zone, steps))
    if apply:
        move_along(game, zone, me, found[0])
    return found


def cost_of(zone: Zone, steps: list[Cell]) -> int:
    return sum(2 if zone.rough(cell) else 1 for cell in steps[1:])


def goal_of(game: Game, me: Figure, goal):
    """(the square a goal names, the figure's name when it names a figure else None), or a reason."""
    if isinstance(goal, tuple | list):
        return (int(goal[0]), int(goal[1])), None
    other = game.figures.get(str(goal))
    if other is not None:
        if other.zone != me.zone or other.status != "here":
            return f"{other.name} is not here."
        return other.cell, other.name
    try:
        return parse_cell(str(goal)), None
    except ValueError:
        return f"There is no {goal} here."


def plan(game: Game, zone: Zone, me: Figure, goal: Cell, budget: int, label: str | None = None):
    """(path, cost) of the walk to `goal` within `budget`, or why it cannot be walked. `label` names the goal in
    the refusal (a figure's name; else the square's name). Changes nothing."""
    locked = locked_cells(game, zone, me)  # a door whose key it carries is open to it (game/rules/doors.py)
    found = best_end(game, zone, me, goal, locked, budget)  # the quick search, within the budget
    if found is None or distance(found[0][-1], goal) > 1:  # a square nearer the goal may lie beyond the budget
        found = best_end(game, zone, me, goal, locked)
    if found is None:
        return _no_way(game, zone, me, goal, locked)
    if found[1] > budget:
        return f"{label or cell_name(goal)} is out of reach."
    return found


def _no_way(game: Game, zone: Zone, me: Figure, goal: Cell, locked: frozenset) -> str:
    """Why there is no way at all: a locked door on the way (by its name), else none."""
    wide = best_end(game, zone, me, goal, frozenset())
    door = next((d for d in doors_on(zone, wide[0]) if d.cells[0] in locked), None) if wide else None
    if door:
        return f"{door.name[:1].upper()}{door.name[1:]} is locked."
    return "There is no way there."


def best_end(game: Game, zone: Zone, me: Figure, goal: Cell, closed: frozenset, budget: int = FAR):
    """(path, cost) to the goal when it can be stood on, else to the free square nearest it (beside it when one
    can be reached, else within NEAR_GOAL), the cheaper walk among those as near; None when no such square is
    reached. Only the squares within `budget` are searched: with the default (FAR) the whole map, so the end is
    chosen whatever the cost and the caller compares the cost with its own budget."""
    cost, came = search(zone, me.cell, budget, foe_squares(game, me), closed)
    ok = end_test(game, zone, me.id)
    if ok(goal):
        if goal not in cost:
            return None
        return route(came, me.cell, goal), cost[goal]
    near = [c for c in _around(goal, NEAR_GOAL) if c in cost and (c == me.cell or ok(c))]
    if not near:
        return None
    target = min(near, key=lambda c: (distance(c, goal), cost[c], c[1], c[0]))
    return route(came, me.cell, target), cost[target]


def _around(goal: Cell, reach: int) -> list[Cell]:
    """The squares within `reach` of `goal` (on the map or not: the caller looks them up in a search's costs)."""
    x, y = goal
    return [(x + dx, y + dy) for dy in range(-reach, reach + 1) for dx in range(-reach, reach + 1)]


def toward(game: Game, zone: Zone, me: Figure, goal: Cell, budget: int):
    """(path, cost) of as much of the walk to `goal` as `budget` covers, stopping on a square it may end on;
    None when there is no way there at all."""
    found = best_end(game, zone, me, goal, locked_cells(game, zone, me))
    if not found:
        return None
    return cut(game, zone, me, found[0], budget)


def cut(game: Game, zone: Zone, me: Figure, steps: list[Cell], budget: int) -> tuple[list[Cell], int]:
    """The longest start of a route that costs at most `budget` and ends on a square the figure may stop on."""
    ok = end_test(game, zone, me.id)
    costs = [0]
    for cell in steps[1:]:
        costs.append(costs[-1] + (2 if zone.rough(cell) else 1))
    for i in range(len(steps) - 1, 0, -1):
        if costs[i] <= budget and ok(steps[i]):
            return steps[: i + 1], costs[i]
    return [steps[0]], 0


def move_along(game: Game, zone: Zone, me: Figure, steps: list[Cell]) -> None:
    """Put the figure at the end of its route, facing its last step, with the doors on the way open."""
    me.cell = steps[-1]
    if len(steps) > 1:
        me.facing = facing(steps[-2], steps[-1])
    open_on_the_way(game, zone, steps)
    doors.unlock_on_the_way(game, zone, me, steps)  # the bearer of a door's key unlocks it for good


def follow(game: Game, content: Content, hero_id: str, trail=()) -> list[tuple[str, list[Cell]]]:
    """After a hero walks outside a fight: every figure that follows the party on that zone and stands farther than
    FOLLOW_FAR from the hero walks after them. It trails the hero: it joins `trail` (the path the hero just walked)
    at the square it reaches soonest and walks along it to the free square nearest behind the hero, so it turns
    where the hero turned and the followers end in file. With no trail, or none it can walk, it goes to the free
    square within FOLLOW_NEAR of the hero that it reaches soonest. Returns [(figure id, path)] of those who moved."""
    hero = game.figures[hero_id]
    zone = content.zones[hero.zone]
    moved = []
    for fig in _followers(game, hero):
        if distance(fig.cell, hero.cell) <= FOLLOW_FAR:
            continue
        found = _after(game, zone, fig, hero.cell, list(trail))
        if found:
            move_along(game, zone, fig, found)
            moved.append((fig.id, found))
    return moved


def free_spots(game: Game, zone: Zone, around: Cell, ignore=()) -> list[Cell]:
    """The squares of `zone` a figure arriving at `around` may stand on, the nearest by path first (then the
    nearest as the crow flies, then row by row): walkable, not a way out or under a set, nobody on it (except the
    figures `ignore`). An arrival square shut in by a set (the old well's stones round its way out, J26) is searched
    from the nearest open square instead (fix-2: the party could not come up the well)."""
    cost, _ = search(zone, around, FAR, frozenset(), locked_cells(game, zone))
    stops = no_stop(zone) | frozenset(f.cell for f in in_zone(game, zone.id) if f.id not in ignore)
    x, y = around
    if len(cost) == 1 and not zone.walkable(around):  # shut in: round the set, nearest first
        cost, _ = search(zone, _nearest_open(zone, around), FAR, frozenset(), locked_cells(game, zone))
        spots = [c for c in cost if zone.walkable(c) and c not in stops]
        return sorted(spots, key=lambda c: (max(abs(c[0] - x), abs(c[1] - y)), cost[c], c[1], c[0]))
    spots = [c for c in cost if zone.walkable(c) and c not in stops]
    return sorted(spots, key=lambda c: (cost[c], abs(c[0] - x) + abs(c[1] - y), c[1], c[0]))


def _nearest_open(zone: Zone, around: Cell) -> Cell:
    """The walkable square nearest `around` as the crow flies (then row by row); `around` itself when none is."""
    x, y = around
    cells = [(cx, cy) for cy in range(zone.height) for cx in range(zone.width) if zone.walkable((cx, cy))]
    return min(cells, key=lambda c: ((c[0] - x) ** 2 + (c[1] - y) ** 2, c[1], c[0]), default=around)


def _followers(game: Game, hero: Figure) -> list[Figure]:
    return [
        f
        for f in game.figures.values()
        if f.follows == "party" and f.zone == hero.zone and f.status == "here" and f.id != hero.id
    ]


def _after(game: Game, zone: Zone, fig: Figure, leader: Cell, trail: list[Cell]) -> list[Cell] | None:
    """The follower's path: along the leader's trail when it can walk it, else to the nearest square beside them."""
    cost, came = search(zone, fig.cell, FREE_REACH, foe_squares(game, fig), locked_cells(game, zone))
    ok = end_test(game, zone, fig.id)
    behind = range(len(trail) - 2, -1, -1)  # the trail's squares behind the leader, the nearest first
    end = next((i for i in behind if ok(trail[i]) and distance(trail[i], leader) <= FOLLOW_NEAR), None)
    if end is not None:
        reached = [i for i in range(end + 1) if trail[i] in cost]
        join = min(reached, key=lambda i: (cost[trail[i]], -i), default=None)  # the soonest, then the farthest on
        if join is not None and all(c in cost for c in trail[join : end + 1]):
            return route(came, fig.cell, trail[join]) + trail[join + 1 : end + 1]
    return _beside(cost, came, ok, fig.cell, leader)


def _beside(cost: dict, came: dict, ok, start: Cell, leader: Cell) -> list[Cell] | None:
    spots = [c for c in cost if ok(c) and distance(c, leader) <= FOLLOW_NEAR]
    if not spots:
        return None
    best = min(spots, key=lambda c: (cost[c], distance(c, leader), c[1], c[0]))
    return route(came, start, best)
