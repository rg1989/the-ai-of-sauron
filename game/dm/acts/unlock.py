"""unlock {door}: a door of the party's zone with a story lock opens for good (game/rules/doors.py): only when one
of its keepers stands within three squares of it or of a hero, or a hero carries its key; the reason otherwise. Only
in an act with such a door: elsewhere the act is refused and the prompt does not offer it, so the Dappled Downs
plays as before. A hero who carries the key needs no act: they walk through the door.
"""

from game.dm.acts.base import Act, Ctx, Field
from game.table import stage_doors

FIELDS = (Field("door", "the door's cell or name (LOCKED DOORS)"),)
DOC = "open a locked door for good: its keeper is near and agrees, or a hero has its key."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    stage_doors.unlock(stage, str(fields["door"]))


ACT = Act("unlock", FIELDS, DOC, apply)
