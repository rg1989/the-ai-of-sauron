"""The host moves a DM style slider (game/rules/style.py): POST /api/style {"slider": "<id>", "level": 0..top}.

    set_style(table, player, args)   host only (403); no story chosen (409); an unknown slider or a step past the
                                     slider's top (400), in words a player can act on

At any time of a game: in the lobby and in play, also in a fight, while the floor is closed or the table is paused.
The DM is told from its next answer (game/dm/prompt.py builds the system prompt at the answer's start); the patience
judge from the next line. The change is one state beat {"what": "style", "slider", "level"}; the same step again is
none. A job running meanwhile keeps the host's step (game/table/seats.py carry_owners).
"""

from game.rules import style
from game.table import seats
from game.table.errors import BAD_INPUT, NOT_HOST, NOT_NOW, NOT_YOURS, Refused

UNKNOWN = "There is no such slider: " + ", ".join(s.id for s in style.SLIDERS) + "."


def set_style(table, player, args: dict) -> None:
    if not seats.is_host(table.game, player.id):
        raise Refused(NOT_YOURS, NOT_HOST)
    if table.game.phase == "menu":
        raise Refused(NOT_NOW, seats.NO_STORY)
    sid = str(args.get("slider", ""))
    if not style.known(sid):
        raise Refused(BAD_INPUT, UNKNOWN)
    level, top = args.get("level"), style.top(table.content, sid)
    if not isinstance(level, int) or isinstance(level, bool) or not 0 <= level <= top:
        raise Refused(BAD_INPUT, f"{style.slider(sid).name} goes from 0 to {top}.")
    if level == style.level_of(table.game, table.content, sid):
        return  # nothing changed: no beat
    style.choose(table.game, table.content, sid, level)
    table.publish_state(what="style", slider=sid, level=level)
