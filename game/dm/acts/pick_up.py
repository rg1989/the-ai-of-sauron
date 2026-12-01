"""pick_up {who, item}: a ground item within 1 square goes into a free hand (a hero's pack when both are full)."""

from game.dm.acts.base import Act, Ctx, Field, figure, hero_of_player

FIELDS = (
    Field("who", "a figure id from the BOARD"),
    Field("item", "a ground item id within 1 square"),
)
DOC = "a ground item id within 1 square."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    fig = figure(stage, fields["who"])
    hero_of_player(stage, fig, ctx, "picks things up")
    spent = stage.game.fight is not None and stage.game.fight.action_used
    stage.pick_up(fig.id, fields["item"])
    if stage.game.fight is not None and stage.game.fight.action_used and not spent:
        ctx.used = True


ACT = Act("pick_up", FIELDS, DOC, apply)
