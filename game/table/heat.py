"""The host sets how a mature act's intimate scenes are told (docs/notes/mature.md, point 2): POST /api/heat {"level":
"veiled" | "explicit"}, a table setting as the difficulty is (game/table/level.py).

    set_heat(table, player, args)   host only (403); an unknown level (400); an act with no rating has none (400)

At any time of a game: in the lobby and in play, also while the floor is closed or the table is paused. The DM is
told the new level from its next answer (game/dm/prompt.py builds the system prompt at the answer's start). The
change is one state beat {"what": "heat", "level"}; it moves the adult slider (game/rules/style.py) to Veiled or
Explicit; every screen shows a calm note ("Scenes: Explicit"). A job running meanwhile keeps the new level
(game/table/seats.py carry_owners). A new game starts at the act's adult step again. The screens set the scenes
with the adult slider now (the style command); this command stays for the API.

Who is the host (LESSONS R44): this Mac ("host"), else the player the game names its host (the first screen in);
a screen that sends the id "host" or a "gate:" id is nobody (game/table/identity.py).
"""

from game.content.mature import is_mature
from game.rules import style
from game.state.romance import HEATS, known_heat
from game.table import seats
from game.table.errors import BAD_INPUT, NOT_HOST, NOT_NOW, NOT_YOURS, Refused

NO_LEVEL = "This story has no intimate scenes to set."
UNKNOWN = f"There is no such level: {' or '.join(heat.name for heat in HEATS)}."


def set_heat(table, player, args: dict) -> None:
    if not seats.is_host(table.game, player.id):
        raise Refused(NOT_YOURS, NOT_HOST)
    if table.game.phase == "menu":
        raise Refused(NOT_NOW, seats.NO_STORY)
    if not is_mature(table.content):
        raise Refused(BAD_INPUT, NO_LEVEL)
    level = str(args.get("level", ""))
    if not known_heat(level):
        raise Refused(BAD_INPUT, UNKNOWN)
    if level == style.heat(table.game, table.content):
        return
    style.choose(table.game, table.content, "adult", style.EXPLICIT if level == "explicit" else style.VEILED)
    table.publish_state(what="heat", level=level)
