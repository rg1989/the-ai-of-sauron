"""Sorting a player's message before the DM (docs/decisions.md section 4).

    sort(stage, hero, text) -> Sorted | None     Sorted("walk", goal, words) or Sorted("pass"); None: the DM answers
    walk(stage, hero, goal) -> struck | None     the walk as a click walks (dash), on a trial; None when refused
    read_answers(answers, goals, words, my_turn) -> Sorted | None    the thresholds on one ask's answers

One `clef` ask with two questions: `doing` (walk, pass or other) and `where` (one option per named place of the zone
the party has seen, near the hero, and per figure the party sees, ids p0...; and "none"). A walk needs `doing` walk
at WALK_SURE or more and one place at PLACE_SURE or more (two names of one square add up: "The statue of Thimble
the First" 0.63 and "thimble statue" 0.28 is the statue at 0.91); a pass needs `doing` pass at PASS_SURE or more,
in a fight on this hero's turn. The thresholds are on the probabilities: sorting is the one decision that is not
rolled. The walk goes only to a place of the zone's own list, for the speaking hero only (LESSONS O6). No decider, a
failed ask or anything less sure: None, and the DM answers as before.
"""

import logging
from dataclasses import dataclass

from game.dm.board_text import NEAR_PARTY, area_places, thing_places
from game.rules import sight
from game.rules.grid import distance
from game.table.refusal import Refused

log = logging.getLogger("game.table.sorting")

WALK_SURE = 0.90
PLACE_SURE = 0.70
PASS_SURE = 0.90
NEAR = NEAR_PARTY  # named things this close to the hero are offered, as the BOARD lists them; areas always
NONE = "none"
DOING = {
    "walk": "only move to a place or person, nothing more",
    "pass": "end their turn or do nothing",
    "other": "anything else: talk, attack, use, take, look, search, cast, or more than one thing",
}


@dataclass(frozen=True)
class Sorted:
    doing: str  # "walk" | "pass"
    goal: object = None  # a walk's cell or figure id
    words: str = ""  # the place's words, for the log


def sort(stage, hero: str, text: str) -> Sorted | None:
    if stage.decider is None:
        return None
    game = stage.game
    me = game.figures[hero]
    goals, words = where_options(game, stage.content, me)
    questions = _sort_questions(me.name, words)
    answers = stage.decider.ask("clef", state_of(game, stage.content, me, text), questions)
    found = read_answers(answers, goals, words, _my_turn(game, hero))
    log.info("sorted %r: %s", text, found or "for the DM")
    return found


def _sort_questions(name: str, words: dict) -> dict:
    return {
        "doing": {"type": "choice", "instructions": f"What does the player ask {name} to do?", "criteria": DOING},
        "where": {"type": "choice", "instructions": f"Where does the player ask {name} to go?", "criteria": words},
    }


def walk(stage, hero: str, goal):
    """The hero's walk, exactly as a click walk (stage.walk with dash), tried on a fork: kept when it stands."""
    trial = stage.fork()
    try:
        struck = trial.walk(hero, goal, dash=True)
    except Refused as why:
        log.info("sorted walk refused: %s", why)
        return None
    stage.adopt(trial)
    return struck


def where_options(game, content, me) -> tuple[dict, dict]:
    """({option id: goal}, {option id: words}): the places the party has seen, the figures it sees, and none."""
    goals: dict = {}
    words: dict = {}
    for name, cell in _places(game, content, me):
        _offer(goals, words, tuple(cell), name)
    shown = sight.in_sight(game, content)
    for fig in game.here():
        if fig.id in shown and fig.id != me.id:
            _offer(goals, words, fig.id, fig.name)
    words[NONE] = "no place: the player is not going anywhere"
    return goals, words


def _places(game, content, me) -> list[tuple[str, tuple]]:
    """The zone's areas and the named things near the hero, on squares the party has seen, each name once."""
    zone = content.zones[game.zone]
    known = sight.known(game, content)
    places = list(area_places(zone))
    places += [(name, cell) for name, cell, _ in thing_places(zone) if distance(cell, me.cell) <= NEAR]
    kept: dict[str, tuple] = {}
    for name, cell in places:
        key = " ".join(name.lower().split())
        if tuple(cell) in known and key not in kept:
            kept[key] = (name, cell)
    return list(kept.values())


def _offer(goals: dict, words: dict, goal, name: str) -> None:
    pid = f"p{len(goals)}"
    goals[pid] = goal
    words[pid] = name


def state_of(game, content, me, text: str) -> str:
    zone = content.zones[game.zone]
    battle = game.fight
    if battle is None:
        fight = "No fight is on."
    else:
        fight = f"A fight is on; it is {game.figures[battle.current].name}'s turn."
    act = content.act
    return (
        f"Story: {act.name} in {zone.name}. {fight}\n"
        f"The player of the hero {me.name} typed this message for their hero:\n"
        f'"{text}"'
    )


def _my_turn(game, hero: str) -> bool:
    return game.fight is not None and game.fight.current == hero


def read_answers(answers, goals: dict, words: dict, my_turn: bool) -> Sorted | None:
    doing = _odds(answers, "doing")
    if my_turn and doing.get("pass", 0.0) >= PASS_SURE:
        return Sorted("pass")
    if doing.get("walk", 0.0) < WALK_SURE:
        return None
    where = _odds(answers, "where")
    sure: dict = {}  # two names of one square (the old well, well) are one place: their odds add up
    for pid, p in where.items():
        if pid in goals:
            sure[goals[pid]] = sure.get(goals[pid], 0.0) + p
    if not sure:
        return None
    goal = max(sure, key=sure.get)
    if sure[goal] < PLACE_SURE:
        return None
    named = max((pid for pid in goals if goals[pid] == goal), key=lambda pid: where.get(pid, 0.0))
    return Sorted("walk", goal, words[named])


def _odds(answers, question: str) -> dict[str, float]:
    answer = answers.get(question) if isinstance(answers, dict) else None
    odds = answer.get("probabilities") if isinstance(answer, dict) else None
    if not isinstance(odds, dict):
        return {}
    out = {}
    for option, p in odds.items():
        try:
            out[str(option)] = float(p)
        except (TypeError, ValueError):
            continue
    return out
