"""bond {hero, person, to}: a person's bond with a hero moves one step up or down the ladder stranger, warm, close,
lover (game/table/stage_romance.py). Only in a mature act: elsewhere it is refused and the prompt does not offer it,
so an act with no rating reads and plays as before. The person has a romance (THE ROMANCES of the system prompt);
the two stand in the same zone; not in a fight. A move up keeps the person's pace, counted in talks, and the
romance's limit (game/table/romance_pace.py); this reply is a talk when it answers that hero's player.
"""

from game.dm.acts.base import Act, Ctx, Field
from game.table import stage_romance

FIELDS = (
    Field("hero", "a hero's figure id"),
    Field("person", "the id of a person with a romance"),
    Field("to", "the new bond: stranger, warm, close or lover"),
)
DOC = "move a person's bond with a hero one step (stranger, warm, close, lover) when what happened earns it."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    hero = str(fields["hero"])
    talking = ctx.said is not None and ctx.hero == hero
    stage_romance.bond(stage, hero, str(fields["person"]), str(fields["to"]), talking)


ACT = Act("bond", FIELDS, DOC, apply)
