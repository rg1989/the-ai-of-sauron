"""rest {rest}: the party rests, short (an hour) or long (a night, only where the zone allows it) ("we rest").
Only when a hero's player asked for it; never in a fight or while a foe that noticed the party is about
(game/rules/rest.py). The next thing anyone does ends the rest."""

from game.dm.acts.base import Act, Ctx, Field
from game.table import stage_rest
from game.table.refusal import Refused

FIELDS = (Field("rest", "short or long", "choice", True, ("short", "long")),)
DOC = "long only where the zone allows."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    if ctx.hero is None:
        raise Refused("A rest is only for when a player asks for one.")
    stage_rest.rest(stage, fields["rest"])


ACT = Act("rest", FIELDS, DOC, apply)
