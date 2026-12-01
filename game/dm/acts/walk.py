"""walk {who, to}: a person or creature to a figure, a named place or a cell; a hero only when their player asked.

A posted figure stays at its post. In a fight a member walks only on its own turn (creatures by code), within its
movement left; a hero may dash, spending the action.
"""

from game.dm.acts.base import Act, Ctx, Field, fighting_out_of_turn, figure, goal_of, hero_of_player
from game.table.refusal import Refused

FIELDS = (
    Field("who", "a figure id from the BOARD"),
    Field("to", "a figure id, a named place or a cell"),
)
DOC = "a figure id, place or cell. Not a posted figure; a hero only if their player asked."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    fig = figure(stage, fields["who"])
    hero_of_player(stage, fig, ctx, "walks")
    if fig.posted:
        raise Refused(f"{fig.name} is posted and stays at their post.")
    if fighting_out_of_turn(stage, fig):
        raise Refused(f"{fig.name} moves only on their own turn: creatures act by code.")
    stage.walk(fig.id, goal_of(stage, fields["to"]))


ACT = Act("walk", FIELDS, DOC, apply)
