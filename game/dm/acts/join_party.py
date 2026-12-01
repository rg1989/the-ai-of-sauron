"""join_party {who}: a companion or a hired guide follows the party, through exits too. Not a posted figure."""

from game.dm.acts.base import Act, Ctx, Field, figure
from game.table.refusal import Refused

FIELDS = (Field("who", "a person or creature here"),)
DOC = "a companion or hired guide."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    fig = figure(stage, fields["who"])
    if fig.posted:
        raise Refused(f"{fig.name} is posted and stays at their post.")
    stage.join_party(fig.id)


ACT = Act("join_party", FIELDS, DOC, apply)
