"""steal {who, from, item?}: the hero whose player spoke lifts one thing off a figure (game/table/stage_steal.py,
the rule of the menu's Steal). Code rolls; it ends the steps like a check: the DM is asked again with the RESULT,
which says what was really taken or who caught whom. It counts as one of the answer's checks; after it, neither a
second steal nor a Sleight of Hand check rolls again in that answer (a playtest: a failed steal re-rolled as a check).
"""

from game.dm.acts.base import MAX_CHECKS, Act, Ctx, Field, figure, hero_of_player
from game.table.refusal import Refused

FIELDS = (
    Field("who", "the hero whose player spoke"),
    Field("from", "the figure id stolen from"),
    Field("item", "an item id it carries", required=False),
)
DOC = "no check; code rolls, RESULT."
ROLLED = "The steal is rolled: tell its RESULT, with no second roll for it."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    if ctx.stole:
        raise Refused(ROLLED)
    if ctx.checks >= MAX_CHECKS:
        raise Refused("No more checks in this answer: tell what happens from the results.")
    thief = figure(stage, fields["who"])
    hero_of_player(stage, thief, ctx, "steals")
    mark = figure(stage, fields["from"], "from")
    out = stage.steal(thief.id, mark.id, fields.get("item") or None)
    ctx.result = f"{out['result']} {out['fact']}"
    ctx.checks += 1
    ctx.stole = True
    ctx.stop = True
    ctx.used = True


ACT = Act("steal", FIELDS, DOC, apply)
