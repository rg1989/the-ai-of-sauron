"""The act's progress names things that exist: a zone's `opens` (game/table/jobs.py) and a cutscene's `when`
(game/table/triggers.py). A zone opens at the start (`"start"`) or by one of {"pages": N}, {"enter": "<zone of the
act>"}, {"quest": "<quest id>"} (game/rules/quests.py progress). A cutscene's `when` names triggers the table knows,
each with a value that exists: start true, a zone of the act (enter, in), a person of the act, a page count from 1,
a quest.
(The level milestones are check_levels.py's.)

    problems(content) -> list[str]
"""

from game.content.model import Content
from game.table.triggers import TRIGGERS

OPENS = ("pages", "enter", "quest")


def problems(content: Content) -> list[str]:
    act = content.act
    out = []
    for entry in act.zones:
        what = f"act {act.id}: zone {entry['zone']} opens"
        opens = entry.get("opens")
        if opens == "start":
            continue
        if not isinstance(opens, dict) or len(opens) != 1 or next(iter(opens)) not in OPENS:
            out.append(f"{what} {opens!r}: give start, pages, enter or quest (one of them)")
            continue
        out += [f"{what} by {p}" for p in _value(content, *next(iter(opens.items())))]
    for scene in act.cutscenes:
        out += [f"cutscene {scene.id}: when {p}" for p in _when(content, scene.when)]
    return out


def _when(content: Content, when: dict) -> list[str]:
    if not when:
        return ["is empty: give a trigger"]
    out = []
    for name, value in when.items():
        if name not in TRIGGERS:
            out.append(f"{name} is no trigger (use {', '.join(TRIGGERS)})")
        else:
            out += _value(content, name, value)
    return out


def _value(content: Content, name: str, value) -> list[str]:
    """What is wrong with one trigger or opening and its value, said after its name and value."""
    act = content.act
    known = {
        "start": value is True,
        "pages": isinstance(value, int) and not isinstance(value, bool) and value >= 1,
        "enter": value in {entry["zone"] for entry in act.zones},
        "meet": value in act.people,
        "in": value in {entry["zone"] for entry in act.zones},
        "quest": value in {q.get("id") for q in act.quests},
    }
    if known.get(name, True):
        return []
    need = {
        "start": "is true",
        "pages": "is a whole number from 1",
        "enter": "no zone of the act",
        "meet": "no person of the act",
        "in": "no zone of the act",
        "quest": "no quest of the act",
    }
    return [f"{name} {value}: {need[name]}"]
