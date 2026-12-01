"""How long a DM reply may be (docs/notes/mature.md, point 4). The providers' own limit (game/dm/providers/base.py
MAX_TOKENS, 4000) holds for every turn but one of a mature act where an interlude is open or could open now: the
speaking hero stands in a zone with a person of a romance who is lover with them (game/state/romance.py
INTERLUDE). Such a turn asks for ROOM.

Why 8000 (the probe of 2026-11-19, docs/superpowers/specs/2026-11-19-gothic-campaign-design.md section 11): of six
mature prompts through glm-5.3-flash, two came back empty because the model's thinking used the whole length
(max_tokens 700) before any answer. The game turns GLM's thinking off, but a scene played whole is the longest reply
the DM writes (up to 12 lines), and a thinking that runs anyway must not eat it: twice the usual length, the length
the Gemini provider already gives where thinking counts. On the flat subscription a longer limit costs nothing; the
model writes only what it needs.

    ROOM
    room(game, content, hero) -> int        ROOM, or 0 (the provider's own)
    intimates(game, content, hero) -> [id]  the courted people standing here who are lover with the hero
                                            (the turn prompt's INTERLUDE part names them: game/dm/prompt_mature.py)
"""

from game.content.mature import courted, is_mature
from game.content.model import Content
from game.state.model import Game
from game.state.romance import INTERLUDE, bond_of

ROOM = 8000


def room(game: Game, content: Content, hero: str | None) -> int:
    if not is_mature(content):
        return 0
    if game.interlude:
        return ROOM
    return ROOM if intimates(game, content, hero) else 0


def intimates(game: Game, content: Content, hero: str | None) -> list[str]:
    fig = game.figures.get(hero) if hero else None
    if not is_mature(content) or fig is None or fig.zone != game.zone:
        return []
    out = []
    for person in courted(content):
        other = game.figures.get(person.id)
        here = other is not None and other.zone == game.zone and other.status == "here"
        if here and bond_of(game, hero, person.id) in INTERLUDE:
            out.append(person.id)
    return out
