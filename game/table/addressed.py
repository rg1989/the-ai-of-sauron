"""Who the DM is answering while it thinks (owner, 2026-11-23: "show some sort of chat bubble with three dots ... as
if it's typing while he's thinking"): the act's person here whose id or any word of whose name (four letters or more,
so not "old" or "the") the player's words hold; else the last of them who spoke in the story's recent lines and still
stands within NEAR squares of the hero; else None, the DM itself. The floor shows it as `who` (game/table/floor.py),
so every screen puts the same typing bubble over the same figure.

    addressed(game, content, hero, text) -> figure id | None
"""

import re

from game.content.model import Content
from game.rules.grid import distance
from game.state.model import Game

NEAR = 4  # squares: someone who spoke with the party and stands this close is still in the talk
RECENT = 6  # log lines looked back through, as the people part of the turn prompt does
WORD = re.compile(r"[a-z']+")


def addressed(game: Game, content: Content, hero: str, text: str) -> str | None:
    me = game.figures.get(hero)
    if me is None:
        return None
    here = [f for f in game.here() if f.id in content.act.people and f.side != "hero" and f.status == "here"]
    words = set(WORD.findall(text.lower()))
    for f in here:
        if f.id in words or any(len(w) >= 4 and w in words for w in WORD.findall(f.name.lower())):
            return f.id
    near = {f.id for f in here if distance(f.cell, me.cell) <= NEAR}
    return next((line.by for line in reversed(game.log[-RECENT:]) if line.by in near), None)
