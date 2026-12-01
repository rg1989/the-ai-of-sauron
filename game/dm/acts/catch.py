"""catch {who, how}: a creature here is befriended or tricked: it drops everything and leaves the story as the act
says (game/rules/defeat.py): it bursts into pages that fly home to the companion, or (a slay act) it is laid to rest.
A beat catch happens by damage (attack), in code. Never a hero, the companion or a person: only a creature with ways
(or a newcomer of a catalogue kind), never a person the act spares (game/rules/spared.py). DOC is the catch act's
line; a slay act's prompt shows its own (game/dm/prompt.py).
"""

from game.dm.acts.base import Act, Ctx, Field, figure
from game.rules import defeat, spared
from game.table.refusal import Refused

WAYS = ("beat", "befriend", "trick")
FIELDS = (
    Field("who", "a creature's figure id"),
    Field("how", "beat, befriend or trick", kind="choice", choices=WAYS),
)
DOC = defeat.words("catch")["act"]


def apply(stage, fields: dict, ctx: Ctx) -> None:
    fig = figure(stage, fields["who"])
    if fields["how"] == "beat":
        raise Refused(f"A beat catch happens by damage: attack {fig.name} instead.")
    _creature(stage, fig)
    stage.catch(fig.id, fields["how"])
    ctx.used = True


def _creature(stage, fig) -> None:
    if fig.side == "hero":
        raise Refused(f"{fig.name} is a hero and cannot be caught.")
    if fig.id == stage.content.act.companion:
        raise Refused(f"{fig.name} is the companion and cannot be caught.")
    line = spared.sentence(stage.content, fig)
    if line:
        raise Refused(f"{fig.name} cannot be harmed: {line}")
    person = stage.content.act.people.get(fig.id)
    if person is not None and not person.ways:
        raise Refused(f"{fig.name} has no ways to be caught.")


ACT = Act("catch", FIELDS, DOC, apply)
