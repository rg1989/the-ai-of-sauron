"""spawn {kind, name, near, side, holds?}: someone new of a kind the act lets the DM spawn, with a name nobody has,
on the free square beside `near`. At most MAX_SPAWNS a reply; the stagehand keeps at most 3 newcomers at once.
"""

from game.dm.acts.base import MAX_SPAWNS, Act, Ctx, Field, figure
from game.table.refusal import Refused

FIELDS = (
    Field("kind", "a kind the act lets you spawn"),
    Field("name", "a new name, not used in the act"),
    Field("near", "the figure id the newcomer stands beside"),
    Field("side", "friend, foe or neutral", kind="choice", choices=("friend", "foe", "neutral")),
    Field("holds", "an item id for the newcomer's right hand", required=False),
)
DOC = "someone new of a kind you may spawn, new name, beside near. At most 2."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    if ctx.spawned >= MAX_SPAWNS:
        raise Refused(f"At most {MAX_SPAWNS} spawns a reply: use who is on the BOARD.")
    near = figure(stage, fields["near"], "near")
    stage.spawn(fields["kind"], fields["name"], near.id, fields["side"], fields.get("holds"))
    ctx.spawned += 1


ACT = Act("spawn", FIELDS, DOC, apply)
