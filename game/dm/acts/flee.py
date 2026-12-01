"""flee {who}: a creature with a flee rule runs to its flee square and out through the exit there. In a fight only
on its own turn (creatures act by code then): a flee on a hero's turn would be a free dash out of the fight.
"""

from game.dm.acts.base import Act, Ctx, Field, fighting_out_of_turn, figure
from game.table.refusal import Refused

FIELDS = (Field("who", "a creature's figure id"),)
DOC = "a creature with a flee rule."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    fig = figure(stage, fields["who"])
    if fig.side == "hero":
        raise Refused(f"{fig.name} is a hero: their player decides where they go.")
    if fighting_out_of_turn(stage, fig):
        raise Refused(f"{fig.name} runs only on their own turn: creatures act by code.")
    stage.flee(fig.id)


ACT = Act("flee", FIELDS, DOC, apply)
