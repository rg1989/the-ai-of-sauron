"""A creature's turn, played by code: flee if its rule says so, else attack a hero in reach, else walk toward the
nearest hero and attack if it got there. The DM only narrates what happened.

A flee rule (Person.flees in the act): {"when": "alone" | "hurt", "to": cell, "exit": cell, "then": {"zone",
"cell"}}. "alone": no other standing member of its group on its zone; "hurt": at half its HP or less. A flee is a
dash (up to twice its speed) toward "to"; on reaching it the creature leaves through "exit" and stands at "then"
in the other zone. Posted creatures never walk away from their post. A hidden hero is chosen only while no other
hero is there; at the start of its turn (run) a creature finds the hidden heroes it sees (game/rules/hide.py).

The decider may choose for it (docs/decisions.md section 3, game/table/creature_mind.py): `choices` lists what it
can do this turn (the heroes it can strike by the plan's own reach rules: from where it stands, else after its
move; and whether its flee rule fires), and `plan(..., prefer=)` takes the pick. `prefer=None` is today's plan.
"""

from dataclasses import dataclass

from game.content.model import Content, Zone
from game.rules import hide, masteries
from game.rules.attack import RANGED, resolve
from game.rules.board import in_zone, locked_cells, open_doors, same_team, standing
from game.rules.grid import adjacent, distance, line_of_sight, parse_cell
from game.rules.spells import spent_refusal
from game.rules.walk import best_end, cut, free_spots, move_along, toward
from game.state.model import Attack, Figure, Game

Cell = tuple[int, int]
FLEE = "flee"  # prefer: run when the rule fires (as today)
FIGHT = "fight"  # prefer: the flee rule is passed over this turn; the plan's own target


@dataclass(frozen=True)
class Choices:
    heroes: tuple[str, ...]  # the heroes it can strike this turn, by id
    flee: bool  # its flee rule fires now and it has a way to run


def choices(game: Game, content: Content, creature_id: str) -> Choices:
    """What the creature can do this turn. Changes nothing."""
    me = game.figures[creature_id]
    zone = content.zones[me.zone]
    flee = _flee(game, content, zone, me) is not None
    here = _strikable(game, zone, me, me.cell)
    if here or me.posted:
        return Choices(tuple(sorted(h.id for h in here)), flee)
    locked = locked_cells(game, zone)
    after = [h.id for h in _heroes(game, me) if _walk_and_strike(game, zone, me, h, locked)]
    return Choices(tuple(sorted(after)), flee)


def plan(game: Game, content: Content, creature_id: str, prefer: str | None = None) -> list[tuple]:
    """The steps of the creature's turn, in order: [("flee", path, exit cell)], or [("walk", path)?,
    ("attack", hero id, attack id)?]; [] when it does nothing. Changes nothing. `prefer`: a hero id (the target
    when it can be struck this turn, else the plan's own pick; the flee is passed over), FIGHT (no flee this
    turn), FLEE or None (today's plan)."""
    me = game.figures[creature_id]
    zone = content.zones[me.zone]
    fleeing = _flee(game, content, zone, me)
    if fleeing and prefer in (None, FLEE):
        return [fleeing]
    target = _preferred(game, me, prefer)
    if target is not None:
        chosen = _plan_on(game, zone, me, target)
        if chosen:
            return chosen
    return _own_plan(game, zone, me)


def _own_plan(game: Game, zone: Zone, me: Figure) -> list[tuple]:
    """Attack a hero in reach, else walk toward the nearest hero and attack if it got there."""
    strike = _strike(game, zone, me, me.cell)
    if strike:
        return [strike]
    if me.posted:
        return []
    steps = _approach(game, zone, me)
    if not steps or len(steps) < 2:
        return []
    out = [("walk", steps)]
    strike = _strike(game, zone, me, steps[-1])
    if strike:
        out.append(strike)
    return out


def _preferred(game: Game, me: Figure, prefer: str | None) -> Figure | None:
    if prefer in (None, FLEE, FIGHT):
        return None
    return next((h for h in _heroes(game, me) if h.id == prefer), None)


def _plan_on(game: Game, zone: Zone, me: Figure, hero: Figure) -> list[tuple] | None:
    """Strike `hero` from here, or walk to it and strike when nobody is in reach here; None when it cannot."""
    attack = _attack_on(game, zone, me, me.cell, hero)
    if attack is not None:
        return [("attack", hero.id, attack)]
    if me.posted or _strikable(game, zone, me, me.cell):
        return None  # a hero is in reach here: it does not walk off (the plan's own reach rules)
    found = _walk_and_strike(game, zone, me, hero, locked_cells(game, zone))
    if found is None:
        return None
    steps, attack = found
    return [("walk", steps), ("attack", hero.id, attack)]


def run(game: Game, content: Content, creature_id: str, rng=None, on_event=None) -> list[tuple]:
    """Play the creature's turn. Returns what happened, in order: ("flee", id, path, exit cell) when it left the
    zone, ("walk", id, path), ("attack", the attack.resolve result). `on_event` is told each move (the flee or
    walk tuple) and each event of the attack ("hit", "drop", ...) right after its change is made. The caller ends
    the turn."""
    me = game.figures[creature_id]
    hide.find(game, content, creature_id)  # at the start of its turn it finds the hidden heroes it sees
    events = []
    for step in plan(game, content, creature_id):
        event = _play(game, content, me, step, rng, on_event)
        if event is not None:
            events.append(event)
    return events


def _play(game: Game, content: Content, me: Figure, step: tuple, rng, on_event) -> tuple | None:
    """One step of the turn, played. An attack tells its own events to the hook; a move is told here."""
    if step[0] == "attack":
        result = resolve(game, content, me.id, step[1], step[2], rng, on_event)
        return ("attack", result) if isinstance(result, dict) else None
    if step[0] == "flee":
        event = run_flee(game, content, me, step[1], step[2])
    else:
        _walk(game, content, me, step[1])
        hide.find(game, content, me.id)
        event = ("walk", me.id, step[1])
    if on_event is not None:
        on_event(event)
    return event


def _flee(game: Game, content: Content, zone: Zone, me: Figure):
    person = content.act.people.get(me.id)
    rule = person.flees if person else None
    if not rule or me.zone != person.zone or not _fires(game, me, rule.get("when")):
        return None
    path = flee_route(game, content, me, 2 * masteries.speed_of(game, me))
    if path is None:
        return None  # no way to run: it fights on
    return ("flee", path, _cell(rule["exit"]))


def flee_route(game: Game, content: Content, me: Figure, budget: int) -> list[Cell] | None:
    """As much of the way to its flee square as `budget` squares cover, or None when it cannot run at all (it has
    no flee rule, or no step to take). The one route of a flee: the stagehand plays it too."""
    person = content.act.people.get(me.id)
    rule = person.flees if person else None
    if not rule or me.zone != person.zone:
        return None  # a flee rule names squares of the creature's own zone: elsewhere it fights on
    to = _cell(rule["to"])
    found = toward(game, content.zones[me.zone], me, to, budget)
    if not found or (len(found[0]) < 2 and me.cell != to):
        return None
    return found[0]


def _fires(game: Game, me: Figure, when: str | None) -> bool:
    if when == "hurt":
        return me.hp * 2 <= me.max_hp
    if when == "alone":
        friends = [f for f in in_zone(game, me.zone) if f.id != me.id and standing(f)]
        return me.group is None or not any(f.group == me.group for f in friends)
    return False


def _cell(value) -> Cell:
    if isinstance(value, list | tuple):
        return int(value[0]), int(value[1])
    return parse_cell(value)


def _heroes(game: Game, me: Figure) -> list[Figure]:
    """The standing figures it may go for: a foe the heroes and the party's friends in the fight, a friend of the
    party the foes of the fight (game/rules/allies.py); a hidden one only while no other is there (marks.py)."""
    found = [f for f in in_zone(game, me.zone) if standing(f) and against(game, me, f)]
    hidden = game.fight.hidden if game.fight is not None else []
    seen = [f for f in found if f.id not in hidden]
    return seen or found


def against(game: Game, me: Figure, other: Figure) -> bool:
    """`other` is one `me` goes for in a fight (game/table/creature_mind.py lists them too)."""
    fighting = game.fight.order if game.fight is not None else ()
    if me.side == "friend":
        return other.side == "foe" and other.id in fighting
    return other.side == "hero" or (other.side == "friend" and other.id in fighting)


def _can_hit(game: Game, zone: Zone, attack: Attack, cell: Cell, hero: Figure) -> bool:
    gap = distance(cell, hero.cell)
    reach = (attack.range or attack.reach) if attack.kind in RANGED else attack.reach
    return gap <= reach and line_of_sight(zone, cell, hero.cell, open_doors(game, zone.id))


def _usable_attacks(me: Figure) -> list[Attack]:
    return [a for a in me.attacks if a.roll != "heal" and spent_refusal(me, a) is None]


def _strike(game: Game, zone: Zone, me: Figure, cell: Cell):
    """("attack", hero, attack) for the first of its attacks that can hit a hero from `cell`, or None."""
    heroes = _heroes(game, me)
    for attack in _usable_attacks(me):
        targets = [h for h in heroes if _can_hit(game, zone, attack, cell, h)]
        if targets:
            return ("attack", _pick(game, me, targets).id, attack.id)
    return None


def _attack_on(game: Game, zone: Zone, me: Figure, cell: Cell, hero: Figure) -> str | None:
    """The first of its attacks that can hit `hero` from `cell`."""
    return next((a.id for a in _usable_attacks(me) if _can_hit(game, zone, a, cell, hero)), None)


def _strikable(game: Game, zone: Zone, me: Figure, cell: Cell) -> list[Figure]:
    return [h for h in _heroes(game, me) if _attack_on(game, zone, me, cell, h) is not None]


def _walk_and_strike(game: Game, zone: Zone, me: Figure, hero: Figure, locked) -> tuple[list[Cell], str] | None:
    """(the walk toward `hero` its movement covers, the attack that hits it from there), or None."""
    found = best_end(game, zone, me, hero.cell, locked)
    if not found:
        return None
    steps = cut(game, zone, me, found[0], _budget(game, me))[0]
    if not steps or len(steps) < 2:
        return None
    attack = _attack_on(game, zone, me, steps[-1], hero)
    return (steps, attack) if attack is not None else None


def _pick(game: Game, me: Figure, targets: list[Figure]) -> Figure:
    """The hero beside one of its friends first (pack tactics), then the most hurt."""
    friends = [f for f in in_zone(game, me.zone) if f.id != me.id and standing(f) and same_team(f, me)]

    def beside_friend(hero: Figure) -> bool:
        return any(adjacent(f.cell, hero.cell) for f in friends)

    return min(targets, key=lambda h: (not beside_friend(h), h.hp, h.id))


def _budget(game: Game, me: Figure) -> int:
    fight = game.fight
    if fight is not None and fight.current == me.id:
        return fight.move_left
    return masteries.speed_of(game, me)


def _approach(game: Game, zone: Zone, me: Figure) -> list[Cell] | None:
    """As much of the walk toward the hero it reaches soonest as its movement covers."""
    routes = []
    locked = locked_cells(game, zone)
    for hero in _heroes(game, me):
        found = best_end(game, zone, me, hero.cell, locked)
        if found:
            routes.append((found[1], hero.id, found[0]))
    if not routes:
        return None
    _, _, steps = min(routes)
    return cut(game, zone, me, steps, _budget(game, me))[0]


def _walk(game: Game, content: Content, me: Figure, steps: list[Cell]) -> None:
    zone = content.zones[me.zone]
    move_along(game, zone, me, steps)
    fight = game.fight
    if fight is not None and fight.current == me.id:
        fight.move_left = max(0, fight.move_left - sum(2 if zone.rough(c) else 1 for c in steps[1:]))


def run_flee(game: Game, content: Content, me: Figure, steps: list[Cell], exit_cell: Cell) -> tuple:
    """The dash: along the path, and out through the exit when it reached its flee square."""
    zone = content.zones[me.zone]
    move_along(game, zone, me, steps)
    fight = game.fight
    if fight is not None and fight.current == me.id:
        fight.action_used = True
        fight.move_left = 0
    rule = content.act.people[me.id].flees
    if me.cell != _cell(rule["to"]):
        return ("walk", me.id, steps)
    _leave(game, content, me, rule["then"])
    return ("flee", me.id, steps, exit_cell)


def _leave(game: Game, content: Content, me: Figure, then: dict) -> None:
    """Out through the exit: it stands on the free square nearest its "then" cell in the other zone."""
    dest = content.zones.get(then["zone"])
    spots = free_spots(game, dest, _cell(then["cell"]), ignore=(me.id,)) if dest else []
    if not spots:
        me.status = "gone"
        return
    me.zone = dest.id
    me.cell = spots[0]
