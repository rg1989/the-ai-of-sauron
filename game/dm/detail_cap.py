"""The Detail slider kept by code (game/rules/style.py; on live GLM "Terse" was still told at normal length, and a
rule only in the prompt does not hold: LESSONS O4). At Terse a reply keeps its first two say steps, each cut to its
first sentence; at Short its first three, each cut to two sentences. Do steps stay where they are; an open
interlude is never cut (its scene's length is the adult slider's). Every reply the brain sends goes through it
(game/dm/turn.py ask), the repair round's too.

    trimmed(raw, game, content) -> raw     a cut copy, or the reply itself when nothing is cut
"""

import copy
import re

from game.content.model import Content
from game.rules import style
from game.state.model import Game

CAPS = {0: (2, 1), 1: (3, 2)}  # Detail step -> (say steps kept, sentences kept in each)
SENTENCE_END = re.compile(r"(?<=[.!?…])\s+")


def trimmed(raw, game: Game, content: Content):
    cap = CAPS.get(style.level_of(game, content, "detail"))
    if cap is None or game.interlude or not isinstance(raw, dict) or not isinstance(raw.get("steps"), list):
        return raw
    most, sentences = cap
    out = copy.deepcopy(raw)
    kept, said = [], 0
    for step in out["steps"]:
        say = step.get("say") if isinstance(step, dict) else None
        if isinstance(say, dict) and isinstance(say.get("text"), str):
            said += 1
            if said > most:
                continue
            say["text"] = " ".join(SENTENCE_END.split(say["text"].strip())[:sentences])
        kept.append(step)
    out["steps"] = kept
    return out
