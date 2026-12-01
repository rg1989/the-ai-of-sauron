"""stow {who, item}: a hero puts what a hand holds (or the armour worn) into the pack ("I sheathe my sword").
`item` is the item id or the slot (right, left, body). Only when the hero's player said so; in a fight on the hero's
turn, at the book's price (game/rules/gear.py)."""

from game.dm.acts.base import Act, Ctx, Field, figure, hero_of_player

FIELDS = (
    Field("who", "a figure id from the BOARD"),
    Field("item", "an item id held or worn, or a slot"),
)
DOC = "hand or armour to the pack."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    fig = figure(stage, fields["who"])
    hero_of_player(stage, fig, ctx, "changes gear")
    spent = stage.game.fight is not None and stage.game.fight.action_used
    stage.gear(fig.id, "stow", fields["item"])
    if stage.game.fight is not None and stage.game.fight.action_used and not spent:
        ctx.used = True


ACT = Act("stow", FIELDS, DOC, apply)
