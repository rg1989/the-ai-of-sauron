"""drop {who, item}: the figure lets go of an item it holds (or carries in its pack) onto its square."""

from game.dm.acts.base import Act, Ctx, Field, figure, hero_of_player

FIELDS = (
    Field("who", "a figure id from the BOARD"),
    Field("item", "an item id the figure holds"),
)
DOC = "who holds it."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    fig = figure(stage, fields["who"])
    hero_of_player(stage, fig, ctx, "drops things")
    spent = stage.game.fight is not None and stage.game.fight.action_used
    stage.drop(fig.id, fields["item"])
    if stage.game.fight is not None and stage.game.fight.action_used and not spent:
        ctx.used = True


ACT = Act("drop", FIELDS, DOC, apply)
