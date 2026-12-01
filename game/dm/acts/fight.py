"""fight {with}: start a fight with the named figures; every standing hero of the zone is in it, wherever they
stand. Not while a fight is on, and never with a person the act spares (game/rules/spared.py).
"""

from game.dm.acts.base import Act, Ctx, Field, figure
from game.rules import spared
from game.table.refusal import Refused

FIELDS = (Field("with", "the figure ids who fight", kind="list"),)
DOC = "every hero here joins."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    foes = [figure(stage, fid, "with") for fid in fields["with"]]
    for foe in foes:
        line = spared.sentence(stage.content, foe)
        if line:
            raise Refused(f"{foe.name} cannot be harmed: {line}")
    stage.start_fight([f.id for f in foes if f.side != "hero"])


ACT = Act("fight", FIELDS, DOC, apply)
