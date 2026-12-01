"""give {item, from, to}: the giver holds the item, carries it in the pack or has it in stock (what a person can
hand out); or from "ground" with a ground item id near the taker. The taker stands within 2 squares. Only items of
the catalogue exist: a thing nobody has is refused, never handed out.
"""

from game.dm.acts.base import Act, Ctx, Field, figure, hero_of_player
from game.table.refusal import Refused

FIELDS = (
    Field("item", "an item id (held) or a ground item id"),
    Field("from", "the figure id that holds the item, or 'ground'"),
    Field("to", "the figure id who takes it"),
)
DOC = 'from holds it, or "ground" with a ground item id.'


def apply(stage, fields: dict, ctx: Ctx) -> None:
    item, frm = fields["item"], fields["from"]
    if frm != "ground" and item not in stage.content.items:
        raise Refused(f"'{item}' is not an item of the catalogue: nobody has one to give.")
    taker = figure(stage, fields["to"], "to")
    if frm != "ground":
        giver = figure(stage, frm, "from")
        hero_of_player(stage, giver, ctx, "gives things away")
    else:
        hero_of_player(stage, taker, ctx, "picks things up")
    spent = stage.game.fight is not None and stage.game.fight.action_used
    stage.give(item, frm, taker.id)
    if ctx.hero == frm and stage.game.fight is not None and stage.game.fight.action_used and not spent:
        ctx.used = True


ACT = Act("give", FIELDS, DOC, apply)
