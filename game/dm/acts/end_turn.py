"""end_turn {}: in a fight, the hero whose turn it is says they are done. The steps end; the director ends the
turn (the creatures then take theirs)."""

from game.dm.acts.base import Act, Ctx
from game.table.refusal import Refused

FIELDS = ()
DOC = "the current hero's player is done."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    battle = stage.game.fight
    if battle is None:
        raise Refused("There is no fight on: nobody has turns.")
    if battle.current != ctx.hero:
        hero = stage.game.figures.get(ctx.hero) if ctx.hero else None
        raise Refused(f"It is not {hero.name if hero else 'that hero'}'s turn.")
    ctx.end_turn = True
    ctx.stop = True


ACT = Act("end_turn", FIELDS, DOC, apply)
