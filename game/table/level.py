"""The host sets the table's difficulty (docs/SPEC.md section 5a): POST /api/difficulty {"level": "<id>"}.

    set_level(table, player, args)   host only (403); an unknown level is refused with the names (400)

At any time: in the lobby and in play, in a fight and while the floor is closed (it changes no figure on the board
and asks nothing of the DM). It holds from the next roll (game/rules/difficulty.py reads the level at each roll).
The change is one state beat {"what": "difficulty", "level"} with the snapshot after it; every screen shows a calm
note. A job running meanwhile keeps the new level: game/table/seats.py carry_owners and director.Work.
"""

from game.rules import difficulty
from game.table import seats
from game.table.errors import BAD_INPUT, NOT_HOST, NOT_YOURS, Refused

NAMES = [level.name for level in difficulty.LEVELS]
UNKNOWN = f"There is no such difficulty: {', '.join(NAMES[:-1])} or {NAMES[-1]}."


def set_level(table, player, args: dict) -> None:
    if not seats.is_host(table.game, player.id):
        raise Refused(NOT_YOURS, NOT_HOST)
    level = str(args.get("level", ""))
    if not difficulty.known(level):
        raise Refused(BAD_INPUT, UNKNOWN)
    if level == table.game.difficulty:
        return  # nothing changed: no beat, so no second note on every screen
    table.game.difficulty = level
    table.publish_state(what="difficulty", level=level)
