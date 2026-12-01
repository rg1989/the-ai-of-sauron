"""Quests that finish, and progress (docs/contracts.md section 1.2): a quest's `done` rule, checked by the game.

A quest may say `"done"`, one of:
    {"gone": ["<figure id or kind>", ...]}   each figure is caught, slain or rested (game/rules/defeat.py); a kind
                                             counts one gone figure of that kind each time it is named
    {"enter": "<zone>"}                      the party has been there
    {"holds": ["<item>", ...]}               the heroes hold, wear or carry all of them between them
    {"quests": ["<quest id>", ...]}          those quests are done
    {"unlocked": "<door square or name>"}    that door's story lock is open for good (game/rules/doors.py)
    {"told": true}                           the DM says so (the quest act)
A quest with no `done` stays open for ever (the Dappled Downs). Only an open quest is marked done by its rule; a
hidden one waits until the DM opens it.

    finish(game, content) -> [quest ids]      the open quests whose rule holds now become done, in act order, again
                                              until nothing more changes (a quests rule follows the ones it names)
    due(game, content) -> bool                some open quest's rule holds now: finish would mark it done
    why_not(game, content, quest_id, state)   the DM's quest act: "open" a hidden quest not open yet, "done" an open
                                              quest whose rule is told; a reason, else None
    changeable(content) -> bool               some quest of the act has a done rule: the DM is offered the quest act
    progress(game, rule) -> bool              {"pages": N} that many pages home, {"enter": zone} the party has been
                                              there, {"quest": id} that quest is done (levels, zone openings)
    quest_of(content, quest_id) -> dict | None
"""

from collections import Counter

from game.content.model import Content
from game.rules import defeat, doors
from game.state.model import Game

RULES = ("gone", "enter", "holds", "quests", "unlocked", "told")


def quest_of(content: Content, quest_id: str) -> dict | None:
    return next((q for q in content.act.quests if q.get("id") == quest_id), None)


def changeable(content: Content) -> bool:
    return any(isinstance(q.get("done"), dict) for q in content.act.quests)


def finish(game: Game, content: Content) -> list[str]:
    done: list[str] = []
    while True:
        now = [q["id"] for q in content.act.quests if game.quests.get(q["id"]) == "open" and holds(game, content, q)]
        if not now:
            return done
        for quest_id in now:
            game.quests[quest_id] = "done"
        done += now


def due(game: Game, content: Content) -> bool:
    return any(game.quests.get(q["id"]) == "open" and holds(game, content, q) for q in content.act.quests)


def holds(game: Game, content: Content, quest: dict) -> bool:
    """The quest's done rule holds now (a told rule never does by itself)."""
    rule = quest.get("done")
    if not isinstance(rule, dict) or len(rule) != 1:
        return False
    kind, value = next(iter(rule.items()))
    if kind == "gone":
        return _gone(game, content, value)
    if kind == "enter":
        return progress(game, {"enter": value})
    if kind == "holds":
        return not Counter(value) - Counter(_heroes_things(game))
    if kind == "quests":
        return all(game.quests.get(q) == "done" for q in value)
    if kind == "unlocked":
        return any(doors.unlocked(game, zone_id, door) for zone_id, door in doors.named(content, value))
    return False


def _gone(game: Game, content: Content, names: list) -> bool:
    named = {name for name in names if name in game.figures}
    kinds = Counter(name for name in names if name not in named and name in content.kinds)
    for name in names:
        if name in kinds:
            continue
        fig = game.figures.get(name)
        if fig is None or not defeat.gone(fig):
            return False
    ended = Counter(f.kind for f in game.figures.values() if f.id not in named and defeat.gone(f))
    return all(ended[kind] >= count for kind, count in kinds.items())


def _heroes_things(game: Game) -> list[str]:
    things = []
    for fig in game.heroes():
        things += [held.item for held in (*fig.holds.values(), *fig.wears.values(), *fig.pack)]
    return things


def why_not(game: Game, content: Content, quest_id: str, state: str) -> str | None:
    quest = quest_of(content, quest_id)
    if quest is None:
        ids = ", ".join(q["id"] for q in content.act.quests)
        return f"There is no quest {quest_id!r}: use one of {ids}."
    name, now = quest.get("name", quest_id), game.quests.get(quest_id)
    if state == "open":
        if now is not None:
            return f"{name} is already {now}."
        if not quest.get("hidden"):
            return f"{name} is not hidden: it was open from the start."
        return None
    if now == "done":
        return f"{name} is already done."
    if now != "open":
        return f"{name} is not open: open it first (quest, state open) when the heroes learn of it."
    if quest.get("done") != {"told": True}:
        return f"{name} is not yours to finish: the game marks it done itself when its goal is reached."
    return None


def progress(game: Game, rule: dict) -> bool:
    if "pages" in rule:
        return len(game.pages) >= int(rule["pages"])
    if "enter" in rule:
        return game.zone == rule["enter"] or rule["enter"] in game.known
    if "quest" in rule:
        return game.quests.get(rule["quest"]) == "done"
    return False
