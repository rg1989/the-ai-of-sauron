"""The board can keep the act's promises about places: exits link both ways or are closed, everyone stands on a
square a figure can stand on and can be walked up to from the hero spawns, every named object can be walked up to,
a flee rule runs through an exit of its zone, and a cutscene's speakers, stage figures and walkers stand where it
plays, each on a square of its own.

    problems(content) -> list[str]
    reach(zone, starts) -> set[Cell]        every square a walk can get to from `starts` (doors open on the way)
"""

from game.content.model import Content, Zone
from game.rules.grid import cell_name

Cell = tuple[int, int]
USE_EXIT_FROM = 2  # a hero uses an exit from this many squares away (docs/integration.md: travel)


def problems(content: Content) -> list[str]:
    out = []
    for zone in content.zones.values():
        out += exit_problems(content, zone)
        out += reach_problems(content, zone)
    for person in content.act.people.values():
        out += flee_problems(content, person)
    for scene in content.act.cutscenes:
        out += cutscene_problems(content, scene)
    return out


def reach(zone: Zone, starts) -> set[Cell]:
    seen = {cell for cell in starts if zone.walkable(cell)}
    todo = list(seen)
    while todo:
        x, y = todo.pop()
        for step in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if step not in seen and zone.walkable(step):
                seen.add(step)
                todo.append(step)
    return seen


def near(cell: Cell, reached: set[Cell], squares: int = 1) -> bool:
    """The square, or one within `squares` of it, has been reached."""
    x, y = cell
    span = range(-squares, squares + 1)
    return any((x + dx, y + dy) in reached for dx in span for dy in span)


def set_region(zone: Zone, cell: Cell) -> set[Cell]:
    """The squares of the set (or sets side by side) the square stands under; just the square when it is free."""
    region, todo = {cell}, [cell]
    while todo:
        x, y = todo.pop()
        for step in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if step not in region and step in zone.under_sets and cell in zone.under_sets:
                region.add(step)
                todo.append(step)
    return region


def walked_up_to(zone: Zone, cell: Cell, reached: set[Cell]) -> bool:
    """A hero can stand beside the square, or beside the set it lies under (a well three squares long)."""
    return any(near(square, reached) for square in set_region(zone, cell))


def stand_problem(zone: Zone, cell: Cell, who: str) -> list[str]:
    """[] when a figure may stop on this square: on the map, walkable, not under a set, not an exit."""
    if not zone.on_map(cell) or not zone.walkable(cell):
        return [f"{who}: no figure can stand on {cell_name(cell)} in {zone.id}"]
    if cell in zone.under_sets or cell in zone.exits:
        return [f"{who}: {cell_name(cell)} in {zone.id} is under a set or is an exit"]
    return []


def exit_problems(content: Content, zone: Zone) -> list[str]:
    out, reached = [], reach(zone, zone.spawns)
    for cell, way in zone.exits.items():
        what = f"zone {zone.id}: exit {cell_name(cell)} to {way.zone}"
        if way.closed:
            continue
        if way.zone not in content.zones:
            out.append(f"{what}: {way.zone} is not built, so the exit must be closed with a reason")
            continue
        back = content.zones[way.zone].exits.get(way.arrive) if way.arrive else None
        if not back or back.zone != zone.id or back.arrive != cell:
            out.append(f"{what}: does not link back (its arrive square has no exit back to {cell_name(cell)})")
        if not near(cell, reached, USE_EXIT_FROM):
            out.append(f"{what}: no hero can get within {USE_EXIT_FROM} squares of it")
    return out


def reach_problems(content: Content, zone: Zone) -> list[str]:
    reached = reach(zone, zone.spawns)
    out = [
        f"zone {zone.id}: hero spawn {cell_name(cell)} is not walkable"
        for cell in zone.spawns
        if not zone.walkable(cell)
    ]
    for person in content.act.people.values():
        if person.zone != zone.id:
            continue
        found = stand_problem(zone, person.cell, f"person {person.id}")
        if not found and not near(person.cell, reached, 0):
            found = [f"person {person.id}: cannot be walked up to from the hero spawns of {zone.id}"]
        out += found
    for cell, entry in zone.objects.items():
        if not walked_up_to(zone, cell, reached):
            out.append(f"zone {zone.id}: object {cell_name(cell)} ({entry.get('name')}) cannot be walked up to")
    for place in zone.places:
        if not walked_up_to(zone, place["at"], reached):
            out.append(f"zone {zone.id}: place {place.get('name')} cannot be walked up to")
    return out


def flee_problems(content: Content, person) -> list[str]:
    rule, who = person.flees, f"person {person.id}"
    zone = content.zones.get(person.zone)
    if not rule or not zone:
        return []
    out = []
    if rule["exit"] not in zone.exits:
        out.append(f"{who}: flees through {cell_name(rule['exit'])}, which is not an exit of {zone.id}")
    if not near(rule["to"], reach(zone, [person.cell]), 0):
        out.append(f"{who}: cannot run to {cell_name(rule['to'])} from {cell_name(person.cell)}")
    then = content.zones.get(rule["then"]["zone"])
    if not then:
        return out + [f"{who}: flees to {rule['then']['zone']}, which is not built"]
    return out + stand_problem(then, rule["then"]["cell"], f"{who} (after fleeing)")


def scene_zone(content: Content, when: dict) -> str | None:
    """The zone a cutscene plays in, or None when it may play anywhere (a `pages` cutscene)."""
    if when.get("in"):
        return when["in"]
    if when.get("start"):
        return next(entry["zone"] for entry in content.act.zones if entry.get("start"))
    if "enter" in when:
        return when["enter"]
    if "meet" in when:
        met = content.act.people.get(when["meet"])
        return met.zone if met else None
    return None


def cutscene_problems(content: Content, scene) -> list[str]:
    zone_id, what = scene_zone(content, scene.when), f"cutscene {scene.id}"
    people = content.act.people
    out = []
    names = [line["by"] for line in scene.lines] + [step["who"] for step in (*scene.stage, *scene.after)]
    for name in dict.fromkeys(names):
        person = people.get(name)
        if name == "narrator" or (person and person.follows == "party"):
            continue
        if not person or zone_id is None or zone_id not in _zones_of(person):
            out.append(f"{what}: {name} does not stand in {zone_id or 'every zone'} when it plays")
    zone = content.zones.get(zone_id)
    if not zone:
        return out
    out += square_problems(content, scene, zone_id)
    for step in scene.stage:
        out += _walk_problems(zone, people.get(step["who"]), step["cell"], f"{what}: stage for {step['who']}")
    for step in scene.after:
        out += _walk_problems(zone, people.get(step["who"]), step["walk"], f"{what}: walk after for {step['who']}")
    return out


def _zones_of(person) -> set[str]:
    """Where a person may stand when a scene plays: where the act places them, a story move's or a flee's zone."""
    zones = {person.zone} | {m["zone"] for m in person.moves if isinstance(m, dict) and "zone" in m}
    if person.flees:
        zones.add(person.flees["then"]["zone"])
    return zones


def square_problems(content: Content, scene, zone_id: str) -> list[str]:
    """No two figures end a stage or an after walk on one square, nor on the square of someone who stays put."""
    what, out = f"cutscene {scene.id}", []
    for steps, key in ((scene.stage, "cell"), (scene.after, "walk")):
        moving = {step["who"] for step in steps}
        staying = {
            person.cell: person.id
            for person in content.act.people.values()
            if person.zone == zone_id and person.id not in moving and person.follows != "party"
        }
        taken: dict = {}
        for step in steps:
            cell, who = step[key], step["who"]
            if cell in taken:
                out.append(f"{what}: {who} and {taken[cell]} share {cell_name(cell)}")
            elif cell in staying:
                out.append(f"{what}: {who} would stand on {cell_name(cell)}, where {staying[cell]} stands")
            taken.setdefault(cell, who)
    return out


def _walk_problems(zone: Zone, person, goal: Cell, what: str) -> list[str]:
    found = stand_problem(zone, goal, what)
    if found or not person:
        return found
    if goal not in reach(zone, [person.cell]):
        return [f"{what}: {cell_name(goal)} cannot be reached from {cell_name(person.cell)}"]
    return []
