"""leave_party {who}: a follower stops following the party and stays where they stand."""

from game.dm.acts.base import Act, Ctx, Field, figure

FIELDS = (Field("who", "a follower of the party here"),)
DOC = "a follower stays behind."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    stage.leave_party(figure(stage, fields["who"]).id)


ACT = Act("leave_party", FIELDS, DOC, apply)
