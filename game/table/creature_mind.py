"""A creature's choice in a fight (docs/decisions.md section 3): whom it goes for.

    prefer(work, creature_id) -> str | None     a hero id, or None (today's plan)

Before `tactics.plan`, code lists the heroes the creature can strike this turn (`tactics.choices`). A content flee
rule is the story's (the owner: "we don't change the story"): when it fires the creature flees as written and is
never asked. One option or none: no ask. Else one `clef` ask, rolled with the stage's rng (`choose`). No
decider, a failed or capped ask, or an answer that names no option: None, and the plan is today's. It runs in
the director's job thread with no lock held (creatures.turn). The dice, the damage and the narration do not
change.
"""

import logging

from game.decide.choose import choose
from game.rules import tactics
from game.rules.board import in_zone, same_team, standing
from game.rules.grid import adjacent, distance

log = logging.getLogger("game.table.creatures")

MODEL = "clef"
QUESTION = "turn"
PERSONA = 300  # characters of a persona or a kind's tip the state keeps (input tokens are the cost)


def prefer(work, creature_id: str) -> str | None:
    stage = work.stage
    decider = getattr(stage, "decider", None)
    if decider is None:
        return None
    game, content = stage.game, work.content
    if tactics.choices(game, content, creature_id).flee:
        log.info("creature %s: its story flee rule fires, it flees as written", creature_id)
        return None
    criteria = criteria_of(game, content, creature_id)
    if len(criteria) < 2:
        return None
    me = game.figures[creature_id]
    question = {
        "type": "choice",
        "instructions": f"What does {me.name} do on this turn of the fight? Stay in character.",
        "criteria": criteria,
    }
    answers = decider.ask(MODEL, state_of(game, content, creature_id), {QUESTION: question})
    picked = choose(answers.get(QUESTION), stage.rng) if isinstance(answers, dict) else None
    if picked not in criteria:
        log.info("creature %s asked (%s): no answer, its own plan", creature_id, ", ".join(criteria))
        return None
    odds = answers[QUESTION].get("probabilities", {})
    log.info("creature %s asked (%s): picked %s (p %s)", creature_id, ", ".join(criteria), picked, odds.get(picked))
    return picked


def criteria_of(game, content, creature_id: str) -> dict[str, str]:
    """The options of this turn: {hero id: "attack ..."}."""
    can = tactics.choices(game, content, creature_id)
    me = game.figures[creature_id]
    friends = _friends(game, me)
    return {hid: _attack_words(me, game.figures[hid], friends) for hid in can.heroes}


def state_of(game, content, creature_id: str) -> str:
    me = game.figures[creature_id]
    zone = content.zones[me.zone]
    friends = _friends(game, me)
    lines = [
        f"A fight in {zone.name}. You are {me.name}, a {_kind_name(content, me)}: {_about(content, me)}",
        f"Your hit points: {me.hp} of {me.max_hp}.",
        f"Friends still standing: {', '.join(f.name for f in friends) or 'none'}.",
        "The foes:" if me.side == "friend" else "The heroes:",  # a friend of the party goes for the foes
    ]
    for hero in _heroes(game, me):
        beside = ", beside one of your friends" if _beside(hero, friends) else ""
        lines.append(f"- {hero.name}: {hero.hp} of {hero.max_hp} hp, {_squares(me, hero)} away{beside}.")
    recent = game.log[-2:]
    if recent:
        lines.append("Just happened:")
        lines.extend(f"- {line.name}: {line.text[:140]}" for line in recent)
    return "\n".join(lines)


def _attack_words(me, hero, friends) -> str:
    beside = ", beside your friend" if _beside(hero, friends) else ""
    return f"attack {hero.name} ({hero.hp} of {hero.max_hp} hp, {_squares(me, hero)} away{beside})"


def _squares(me, hero) -> str:
    gap = distance(me.cell, hero.cell)
    return f"{gap} square" if gap == 1 else f"{gap} squares"


def _friends(game, me) -> list:
    return [f for f in in_zone(game, me.zone) if f.id != me.id and standing(f) and same_team(f, me)]


def _heroes(game, me) -> list:
    """Whom it may go for: the heroes (and the party's friends who fight), or, for a friend, the foes."""
    return [f for f in in_zone(game, me.zone) if standing(f) and tactics.against(game, me, f)]


def _beside(hero, friends) -> bool:
    return any(adjacent(f.cell, hero.cell) for f in friends)


def _kind_name(content, me) -> str:
    return content.kinds.get(me.kind, {}).get("name", me.kind)


def _about(content, me) -> str:
    person = content.act.people.get(me.id)
    if person is not None and person.persona:
        return person.persona[:PERSONA]
    return str(content.kinds.get(me.kind, {}).get("tip", ""))[:PERSONA]
