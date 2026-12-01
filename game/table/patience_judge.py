"""The judge of a player's own words (docs/notes/patience-design.md section 1): how far the line pulls the game off
its story, before the DM answers it.

    score(stage, hero, text) -> 0..3      0 plays the story, 1 a harmless joke, 2 absurd or crude, 3 breaks the game

One short ask of the DM's own model (owner, 2026-11-23: "Just use the main model we use for everything"; it was
a `clef` question, which scored "I go into the inn." as a joke): the system part is the judge's frame, its
instructions and the four levels (game/rules/patience.py); the user part is the state it reads: the story's name and
tone, the zone, who is here, the last few lines, the player's words, and in a mature act that flirting and explicit
talk inside the scene are the story. The reply is {"score": n}, rounded leaning lower (patience.rounded). No judge
(stage.judge None), a failed ask or an unreadable answer: 0, and nothing changes.
"""

import logging

from game.dm.brain import BrainError, Unparsable
from game.rules import patience, sight, style

log = logging.getLogger("game.table.patience_judge")


def system() -> str:
    levels = "\n".join(f"{n}: {level}" for n, level in enumerate(patience.CRITERIA))
    return (
        f"{patience.FRAME}\n{patience.INSTRUCTIONS}\nThe levels:\n{levels}\n"
        'Answer with one JSON object and nothing else: {"score": 0, 1, 2 or 3}.'
    )


def score(stage, hero: str, text: str) -> int:
    judge = getattr(stage, "judge", None)
    if judge is None:
        return 0
    try:
        answer = judge.reply(system(), state_of(stage.game, stage.content, hero, text))
    except (BrainError, Unparsable) as why:
        log.info("judged %r: no answer (%s)", text, why)
        return 0
    found = _read(answer)
    log.info("judged %r: %s", text, "no answer" if found is None else f"{found:.2f}")
    return 0 if found is None else patience.rounded(found)


def state_of(game, content, hero: str, text: str) -> str:
    act = content.act
    zone = content.zones.get(game.zone)
    parts = [f"The story: {act.name}. Tone: {act.tone}"]  # the frame is the system part
    adult = style.level_of(game, content, "adult")  # the adult slider (game/rules/style.py)
    if adult >= style.VEILED:
        parts.append(patience.MATURE)
    elif adult == style.ROMANCE:
        parts.append(patience.ROMANCE)
    parts.append(f"Where: {zone.name if zone else game.zone}. {_here(game, content)}")
    recent = [line for line in game.log[-patience.CONTEXT_LINES :] if line.text != text]
    if recent:
        parts.append("What was said just before:\n" + "\n".join(f"{line.name}: {line.text}" for line in recent))
    name = game.figures[hero].name if hero in game.figures else hero
    parts.append(f'{name}\'s player typed: "{text}"')
    return "\n\n".join(parts)


def _here(game, content) -> str:
    shown = sight.in_sight(game, content)
    heroes = [f.name for f in game.here() if f.side == "hero"]
    others = [f.name for f in game.here() if f.side != "hero" and f.id in shown]
    said = f"The heroes: {', '.join(heroes)}."
    return said + (f" Also here: {', '.join(others)}." if others else "")


def _read(answer) -> float | None:
    try:
        return float(answer["score"])
    except (TypeError, KeyError, ValueError):
        return None
