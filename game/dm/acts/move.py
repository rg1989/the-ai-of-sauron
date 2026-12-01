"""move {who, move, target?}: a basic move of a hero's turn in a fight (Dash, Disengage, Dodge, Hide, Help, Shove,
a rogue's Cunning Action three: game/rules/moves.py), only for the hero whose player said it ("I dodge", "I hide
behind the cart"); the same rule code as the action panel's tile. Help and Shove name the foe beside the hero.
Shove works outside a fight too and opens one, as a blow does: then, as for the attack act, the player's own words
must say it (they shove or push, or strike: game/dm/declares.py); a shout is talk.
"""

from game.dm.acts.base import Act, Ctx, Field, figure
from game.dm.declares import declares_attack
from game.rules.moves import CALM, MOVES
from game.table.refusal import Refused

FIELDS = (
    Field("who", "a figure id from the BOARD"),
    Field(
        "move",
        "dash, disengage, dodge, hide, help, shove; cunning-dash/-disengage/-hide (a rogue)",
        kind="choice",
        choices=tuple(MOVES),
    ),
    Field("target", "the figure id attacked", required=False),
)
DOC = (
    "dash, disengage, dodge, hide, help, shove, cunning-* (rogue); the hero who spoke, in a fight; a shove outside "
    "one only if they said shove/push."
)
CALM_WORDS = ["shove", "push"]  # not attack words (game/dm/declares.py ATTACK_WORDS): passed as names
NOT_DECLARED = "the player did not say they shove: answer their words as talk (no move act)."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    fig = figure(stage, fields["who"])
    if fig.id != ctx.hero:
        speaker = stage.game.figures.get(ctx.hero) if ctx.hero else None
        raise Refused(f"Only {speaker.name if speaker else 'the hero whose player spoke'} acts now, not {fig.name}.")
    if stage.game.fight is None and fields["move"] in CALM and not _declared(ctx):
        raise Refused(NOT_DECLARED)
    target = fields.get("target")
    if target:
        target = figure(stage, target, "target").id
    stage.move(fig.id, fields["move"], target or fig.id)  # the rules spend the action or the bonus action


def _declared(ctx: Ctx) -> bool:
    """A move that would open a fight: the player's words must say it (no words: the engine asked)."""
    return ctx.said is None or declares_attack(ctx.said, CALM_WORDS)


ACT = Act("move", FIELDS, DOC, apply)
