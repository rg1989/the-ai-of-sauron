"""The `life` of the act's people (docs/decisions.md sections 2 and 2a, docs/contracts.md 1.2).

    problems(content) -> [sentence]

No `life` key: the default idle life. `[]`: the figure keeps still. Otherwise 2 to 6 activities
{"do", "at"?, "emote"?}: `do` the words the decider reads, `at` a cell or a named place of the person's zone at
most REACH squares from their cell (a foe's at most FOE_REACH: it keeps its post), `emote` one the board plays.
The companion follows the party and has no life.
"""

from game.content.model import Content, Person
from game.rules.grid import distance
from game.table.life_places import place_cell
from game.table.stagehand import EMOTES

REACH = 10  # squares from the person's cell: a posted person stays findable
FOE_REACH = 2  # a foe's activities stay beside its post
KEYS = {"do", "at", "emote"}


def problems(content: Content) -> list[str]:
    out = []
    for person in content.act.people.values():
        if person.life is None:
            continue
        if person.id == content.act.companion:
            out.append(f"person {person.id}: the companion follows the party and has no life")
            continue
        out += _life(content, person)
    return out


def _life(content: Content, person: Person) -> list[str]:
    count = len(person.life)
    if count and not 2 <= count <= 6:
        return [f"person {person.id}: life has {count} activities; give 2 to 6, or [] to keep still"]
    out = []
    for n, entry in enumerate(person.life, start=1):
        out += [f"person {person.id}: life {n}: {why}" for why in _entry(content, person, entry)]
    return out


def _entry(content: Content, person: Person, entry) -> list[str]:
    if not isinstance(entry, dict):
        return ["an activity is {do, at, emote}"]
    out = [f"unknown key {key!r} (an activity has do, at, emote)" for key in sorted(set(entry) - KEYS)]
    if not isinstance(entry.get("do"), str) or not entry["do"].strip():
        out.append("needs its do words")
    if "emote" in entry and entry["emote"] not in EMOTES:
        out.append(f"emote {entry['emote']!r} is not one the board plays ({', '.join(EMOTES)})")
    if "at" in entry:
        out += _place(content, person, entry["at"])
    return out


def _place(content: Content, person: Person, at) -> list[str]:
    zone = content.zones.get(person.zone)
    if zone is None:
        return [f"zone {person.zone} is not built"]
    cell = place_cell(zone, at)
    if isinstance(cell, str):
        return [cell]
    reach = FOE_REACH if person.side == "foe" else REACH
    if distance(cell, person.cell) > reach:
        return [f"{at} is farther than {reach} squares from {person.name}'s post"]
    return []
