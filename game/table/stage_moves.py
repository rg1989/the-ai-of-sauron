"""The stagehand's moves: a group walk and the flee.

A group walk (walk_together): figures that move for the same reason while turns do not matter (a cutscene's stage
and after walks, the party's followers keeping up with a hero) all walk at the same time, in one beat: one walk cue
with "moves": [{"who", "path", "sneak"?, "follows"?}, ...] (docs/contracts.md section 3); one figure alone gets who
and path (a sneaking hero's walk carries "sneak": true, docs/sight-and-sneak.md section 2; a follower's carries
"follows": the hero it walks after). Each walk is
planned on the copy in turn, so no two end on the same square. Only in a fight, on its own turn, a figure walks alone.

The flee: a creature with a flee rule runs along a real path to its flee square and leaves the zone
through the exit there, standing afterwards on the free square nearest its "then" cell in the other zone (Nib dives
into the old well and stands in the Underburrow). A flee in a fight is a dash of twice its speed and uses its turn
when it is its turn; outside a fight it runs as far as a free walk goes. Short of its flee square it only walks.

The route and the leaving are the rules' (game/rules/tactics.py: flee_route, run_flee), so a flee the tactics
planned and a flee the DM asks for are the same: a creature turn passes the planned path in.
"""

from game.rules import masteries, sight, tactics, walk
from game.rules.board import end_test, locked_cells
from game.rules.grid import distance, parse_cell
from game.table.refusal import Refused, refuse_if


def cell_of(value) -> list[int]:
    """[x, y] of a cell, a cell name or [x, y]."""
    if isinstance(value, str):
        return list(parse_cell(value))
    return [int(value[0]), int(value[1])]


def flee(stage, who: str, path=None) -> None:
    """Run `who` out; `path` is the route its tactics planned (None: the rules find it now)."""
    fig = stage.figure(who)
    person = stage.content.act.people.get(who)
    rule = person.flees if person else None
    if not rule:
        raise Refused(f"{fig.name} has nowhere to flee to.")
    game = stage.game
    if path is None:
        budget = 2 * masteries.speed_of(game, fig) if game.fight is not None else walk.FREE_REACH
        path = tactics.flee_route(game, stage.content, fig, budget)
    if not path:
        raise Refused(f"{fig.name} has no way to run.")
    route = [tuple(c) for c in path]
    done = tactics.run_flee(game, stage.content, fig, route, tuple(cell_of(rule["exit"])))
    if done[0] == "walk":
        stage.cue("walk", who=who, path=[list(c) for c in route])
        return
    stage.cue("flee", who=who, path=[list(c) for c in route], exit=cell_of(rule["exit"]))


def walk_together(stage, steps, budget: int | None = None, skip=None) -> list[dict]:
    """Walk each (who, goal) of `steps` and record one walk cue for all who moved. A walk that cannot be made raises
    Refused and changes nothing, unless `skip(who, goal, refused)` is given: then that one figure stays put."""
    trial = stage.fork()
    moves = []
    for who, goal in steps:
        try:
            trial.figure(who)
            found = walk.walk(trial.game, trial.content, who, goal, budget or walk.FREE_REACH)
            refuse_if(found)
        except Refused as refused:
            if skip is None:
                raise
            skip(who, goal, refused)
            continue
        moves.append(move_of(who, found[0]))
    stage.adopt(trial)
    cue_moves(stage, moves)
    return moves


def move_of(who: str, path, sneak: bool = False) -> dict:
    """One figure's walk; a sneaking hero's carries "sneak": true (the board plays it slower)."""
    move = {"who": who, "path": [list(c) for c in path]}
    if sneak:
        move["sneak"] = True
    return move


def keep_up(stage, hero: str, trail) -> list[dict]:
    """The moves of the party's followers after `hero` walked `trail` (game/rules/walk.py follow). Each names the
    hero it follows: the board starts it a beat after the hero and at the hero's pace."""
    found = walk.follow(stage.game, stage.content, hero, trail)
    return [{**move_of(who, path), "follows": hero} for who, path in found]


def cue_moves(stage, moves: list[dict]) -> None:
    """One walk cue for these moves: who and path for one figure, moves for several."""
    if len(moves) == 1:
        stage.cue("walk", **moves[0])
    elif moves:
        stage.cue("walk", moves=moves)


def into_sight(stage, who_list, budget: int) -> None:
    """Every one of `who_list` standing out of the party's sight walks toward the nearest hero until it is seen
    (a cutscene's speaker walks into sight before it speaks), all together. Who cannot get there stays put."""
    game, content = stage.game, stage.content
    shown = sight.in_sight(game, content)
    seen = sight.seen(game, content)
    steps = []
    for who in dict.fromkeys(who_list):
        fig = game.figures.get(who)
        if fig is None or fig.zone != game.zone or fig.status != "here" or who in shown:
            continue
        end = _first_seen(stage, fig, seen, budget)
        if end is not None:
            steps.append((who, end))
    walk_together(stage, steps, budget, skip=lambda *_: None)


def _first_seen(stage, fig, seen, budget: int):
    """The first square of its walk toward the nearest hero that the party sees, or None."""
    game = stage.game
    zone = stage.content.zones[game.zone]
    heroes = [f for f in game.here() if f.side == "hero"]
    if not heroes:
        return None
    hero = min(heroes, key=lambda h: distance(h.cell, fig.cell))
    found = walk.best_end(game, zone, fig, hero.cell, locked_cells(game, zone), budget)
    if found is None:
        return None
    ok = end_test(game, zone, fig.id)
    return next((cell for cell in found[0][1:] if cell in seen and ok(cell)), None)


def seen_walk(stage, fields: dict) -> dict | None:
    """The fields of a walk cue with only the walks the party can see: a figure in sight, or a path over a square
    it sees (it walks into sight, or out of it). None when none is left."""
    game, content = stage.game, stage.content
    shown = sight.in_sight(game, content)
    seen = sight.seen(game, content)
    moves = fields.get("moves") or [{"who": fields.get("who"), "path": fields.get("path", [])}]
    kept = [m for m in moves if m["who"] in shown or any(tuple(c) in seen for c in m["path"])]
    if not kept:
        return None
    if len(kept) == len(moves):
        return fields
    rest = {k: v for k, v in fields.items() if k not in ("moves", "who", "path")}
    if len(kept) == 1:
        return {**rest, **kept[0]}
    return {**rest, "moves": kept}
