"""The stagehand's doors (game/rules/doors.py): a story lock opened for good is one quiet state beat (`what:
"unlock"`, with the door's name and first square); the door's own opening is drawn from the snapshot's
`doors_open`, as a door a walk opens.

    unlock(stage, door)      the DM's unlock: a door of the party's zone by its square or its name, or Refused
    tell_new(stage, before)  the beats of the doors unlocked since Game.doors_unlocked had `before` entries (a walk
                             of a key's bearer)
"""

from game.rules import doors
from game.rules.grid import cell_name
from game.table.refusal import Refused, refuse_if

NO_DOOR = "There is no door {door!r} here: use a door of the BOARD, by its square or its name."
NOT_HERE = "No door of this story opens by an act: leave unlock out."


def unlock(stage, door: str) -> None:
    if not doors.changeable(stage.content):
        raise Refused(NOT_HERE)
    zone = stage.content.zones[stage.game.zone]
    found = doors.find(zone, door)
    if found is None:
        raise Refused(NO_DOOR.format(door=str(door)))
    refuse_if(doors.why_not(stage.game, stage.content, zone, found))
    before = len(stage.game.doors_unlocked)
    doors.unlock(stage.game, zone, found)
    tell_new(stage, before)


def tell_new(stage, before: int) -> None:
    for key in stage.game.doors_unlocked[before:]:
        zone_id, cell = key.split(":", 1)
        door = doors.find(stage.content.zones[zone_id], cell)
        stage.record("state", what="unlock", door=door.name, cell=cell_name(door.cells[0]), zone=zone_id)
