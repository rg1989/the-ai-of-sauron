"""quest {id, state}: the DM opens a hidden quest the heroes just learned of (state open), or says an open quest
whose rule is {"told": true} is done (state done) (game/rules/quests.py why_not). Every other quest is done by the
game when its rule holds. Only in an act whose quests finish (some quest has a `done` rule): elsewhere the act is
refused and the prompt does not offer it, so the Dappled Downs plays as before.
"""

from game.dm.acts.base import Act, Ctx, Field
from game.rules import quests
from game.table.refusal import Refused

STATES = ("open", "done")
FIELDS = (
    Field("id", "a quest id (OPEN QUESTS or HIDDEN QUESTS)"),
    Field("state", "open or done", kind="choice", choices=STATES),
)
DOC = "open a HIDDEN quest the heroes just learned of; done only for an open quest you finish (say so)."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    if not quests.changeable(stage.content):
        raise Refused("This story's quests are not changed by an act: leave quest out.")
    stage.quest(str(fields["id"]), fields["state"])


ACT = Act("quest", FIELDS, DOC, apply)
