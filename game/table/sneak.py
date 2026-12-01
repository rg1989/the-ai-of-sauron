"""The Sneak toggle (docs/sight-and-sneak.md section 2): POST /api/sneak {seat, on}.

    toggle(table, player, args)

The seat's hero walks quietly (`Figure.sneaking`) or normally, outside a fight only (409 "Not in a fight: a fight
is no time to sneak."); the owner's seat with the floor open, like a walk (so no job holds a copy of the game). No
DM call and no figure moves: one state beat {"what": "sneak", "who", "on"} of the table (game/table/cue_names.py
TABLE) with the snapshot after it. A hero who stops sneaking where a hostile on watch now notices it is noticed at
once, as after a walk (game/table/jobs.py after_move). A fight's start ends every hero's sneaking
(game/rules/fight.py start). It does not end a rest: only a deed does (game/table/stage_rest.py).
"""

from game.rules import notice
from game.table.command_kit import actor
from game.table.errors import BAD_INPUT, NOT_NOW, Refused

IN_A_FIGHT = "Not in a fight: a fight is no time to sneak."
ON_OR_OFF = "Sneak is on or off: true or false."


def toggle(table, player, args: dict) -> None:
    hero = actor(table, player, args)
    on = args.get("on")
    if not isinstance(on, bool):
        raise Refused(BAD_INPUT, ON_OR_OFF)
    if table.game.fight is not None:
        raise Refused(NOT_NOW, IN_A_FIGHT)
    table.game.figures[hero].sneaking = on
    table.publish_state(what="sneak", who=hero, on=on)
    if notice.noticed(table.game, table.content):  # heard or seen now that it walks normally
        table.run("after_move", "dm", hero)
