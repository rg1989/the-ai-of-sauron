"""check {who, skill, dc, why}: a hero's ability check, skill check or save, rolled by code. It ends the steps: the
DM is asked again with the RESULT. The DC is held between 5 and 25; at most MAX_CHECKS checks an answer.
"""

from game.dm.acts.base import MAX_CHECKS, Act, Ctx, Field, figure
from game.dm.acts.steal import ROLLED
from game.rules.checks import stat_key
from game.table.refusal import Refused

DC_LOW, DC_HIGH = 5, 25
FIELDS = (
    Field("who", "a hero's figure id"),
    Field("skill", "a skill, an ability or '<ability> save'"),
    Field("dc", "5 trivial, 10 easy, 12-15 medium, 20 hard", kind="int", low=DC_LOW, high=DC_HIGH),
    Field("why", "what the hero attempts, a few words"),
)
DOC = "a hero; dc 5 trivial, 10 easy, 15 medium, 20 hard. Last step: code rolls, RESULT."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    if ctx.checks >= MAX_CHECKS:
        raise Refused("No more checks in this answer: tell what happens from the results.")
    if ctx.stole and _sleight(fields["skill"]):
        raise Refused(ROLLED)
    fig = figure(stage, fields["who"])
    if fig.side != "hero":
        raise Refused(f"{fig.name} is not a hero: only heroes make checks.")
    dc = min(DC_HIGH, max(DC_LOW, int(fields["dc"])))
    ctx.result = stage.check(fig.id, fields["skill"], dc, fields.get("why", ""))
    ctx.checks += 1
    ctx.stop = True
    if fig.id == ctx.hero:
        ctx.used = True


def _sleight(skill) -> bool:
    try:
        return stat_key(str(skill)) == "sleight_of_hand"
    except ValueError:
        return False


ACT = Act("check", FIELDS, DOC, apply)
