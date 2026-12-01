"""emote {who, emote}: a figure here plays an emote the board knows (a hero only when their player asked)."""

from game.dm.acts.base import Act, Ctx, Field, figure, hero_of_player
from game.table.stagehand import EMOTES

FIELDS = (
    Field("who", "a figure id from the BOARD"),
    Field("emote", "one of " + ", ".join(EMOTES)),
)
DOC = ", ".join(EMOTES) + "."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    fig = figure(stage, fields["who"])
    hero_of_player(stage, fig, ctx, "emotes")
    stage.emote(fig.id, str(fields["emote"]).lower())


ACT = Act("emote", FIELDS, DOC, apply, engine=True)
