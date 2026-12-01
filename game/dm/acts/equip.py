"""equip {who, item, slot?}: a hero takes a thing from the pack into a hand or puts on armour ("I draw my dagger").
Only when the hero's player said so; in a fight on the hero's turn, at the book's price (game/rules/gear.py)."""

from game.dm.acts.base import Act, Ctx, Field, figure, hero_of_player

FIELDS = (
    Field("who", "a figure id from the BOARD"),
    Field("item", "an item id in the hero's pack"),
    Field("slot", "right, left or body", "choice", False, ("right", "left", "body")),
)
DOC = "pack to hand, or armour on."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    fig = figure(stage, fields["who"])
    hero_of_player(stage, fig, ctx, "changes gear")
    spent = stage.game.fight is not None and stage.game.fight.action_used
    stage.gear(fig.id, "equip", fields["item"], fields.get("slot"))
    if stage.game.fight is not None and stage.game.fight.action_used and not spent:
        ctx.used = True


ACT = Act("equip", FIELDS, DOC, apply)
