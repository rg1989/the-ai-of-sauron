"""When a cutscene starts: a small registry of triggers, one entry per kind of `when` (docs/SPEC.md section 12).

A cutscene's `when` is {"<trigger>": value}: {"start": true}, {"enter": "<zone>"}, {"meet": "<person id>"},
{"pages": N}, {"quest": "<quest id>"} (that quest is done, game/rules/quests.py), {"in": "<zone>"} (the
party is there: with another trigger, it plays only in that zone; "The crypt opens" never at the inn). Several
triggers in one `when` must all fire at one moment ({"quest": "tools", "meet": "lord"}: once the quest is done,
when a hero meets the lord).
Each trigger says at which moments the table looks at it and whether it fires now:

    begin   the story starts (after the prologue and the opening)
    arrive  the whole party has just come through an exit
    move    a hero walked (outside a fight)
    settle  a job on a hero's turn is done (outside a fight)

    due(game, content, moment) -> Cutscene | None     the first cutscene not yet played whose trigger fires

To add a trigger: write `fires(game, content, value) -> bool`, add it to TRIGGERS with its moments.
"""

from collections.abc import Callable
from dataclasses import dataclass

from game.content.model import Content, Cutscene
from game.rules import sight
from game.rules.board import standing
from game.rules.grid import distance
from game.state.model import Game

MEET = 4  # squares between a hero and the person met


@dataclass(frozen=True)
class Trigger:
    moments: frozenset
    fires: Callable[[Game, Content, object], bool]


def _start(game: Game, content: Content, value) -> bool:
    return bool(value)


def _enter(game: Game, content: Content, zone) -> bool:
    return game.zone == zone


def _meet(game: Game, content: Content, person_id) -> bool:
    person = game.figures.get(str(person_id))
    if person is None or person.zone != game.zone or person.status != "here":
        return False
    if person.id not in sight.in_sight(game, content):
        return False  # met only once the party sees them
    heroes = [f for f in game.here() if f.side == "hero" and standing(f)]
    return any(distance(h.cell, person.cell) <= MEET for h in heroes)


def _pages(game: Game, content: Content, count) -> bool:
    return len(game.pages) >= int(count)


def _in(game: Game, content: Content, zone) -> bool:
    return game.zone == zone


def _quest(game: Game, content: Content, quest_id) -> bool:
    return game.quests.get(str(quest_id)) == "done"


TRIGGERS = {
    "start": Trigger(frozenset({"begin"}), _start),
    "enter": Trigger(frozenset({"arrive"}), _enter),
    "meet": Trigger(frozenset({"move", "arrive", "settle"}), _meet),
    "pages": Trigger(frozenset({"settle", "arrive"}), _pages),
    "quest": Trigger(frozenset({"settle", "arrive", "move"}), _quest),  # with "meet": it plays where that person is
    "in": Trigger(frozenset({"begin", "arrive", "move", "settle"}), _in),  # with another: only in that zone
}


def due(game: Game, content: Content, moment: str) -> Cutscene | None:
    """The first cutscene of the act, not played yet, whose trigger fires at this moment. Never in a fight."""
    if game.fight is not None:
        return None
    for scene in content.act.cutscenes:
        if scene.id in game.played or scene.id == game.cutscene:
            continue
        if _fires(game, content, scene.when, moment):
            return scene
    return None


def _fires(game: Game, content: Content, when: dict, moment: str) -> bool:
    for name, value in when.items():
        trigger = TRIGGERS.get(name)
        if trigger is None or moment not in trigger.moments or not trigger.fires(game, content, value):
            return False
    return bool(when)
