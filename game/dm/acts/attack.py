"""attack {by, target, attack?}: only the hero whose player spoke; code rolls. Outside a fight the blow starts one
with the target's group. Creatures attack only by code (game/rules/tactics.py) on their own turn. A spell is an
attack entry too (fire bolt, magic missile, healing word), cast with the lowest spell slot that can (or a cast with
no slot a feature gives: game/rules/casting.py); the board text lists each hero's spells by attack id and its slots
left (game/dm/board_text.py). The player's own words must declare the blow (game/dm/declares.py): a shout such as
"Oi! Drop those pies!" is talk, never an attack.
"""

from game.dm.acts.base import Act, Ctx, Field, figure
from game.dm.declares import declares_attack, spoken_names
from game.table.refusal import Refused

FIELDS = (
    Field("by", "the attacker's figure id"),
    Field("target", "the figure id attacked"),
    Field("attack", "the attack id (optional)", required=False),
)
DOC = "only when the player's words strike, shoot or cast at someone; code rolls."
NOT_DECLARED = "the player did not say they attack: answer their words as talk (no attack act)."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    by = figure(stage, fields["by"], "by")
    if by.side != "hero":
        raise Refused(f"{by.name} does not attack in a reply: creatures attack by code on their own turn.")
    if by.id != ctx.hero:
        speaker = stage.game.figures.get(ctx.hero) if ctx.hero else None
        raise Refused(f"Only {speaker.name if speaker else 'the hero whose player spoke'} acts now, not {by.name}.")
    if ctx.said is not None and not declares_attack(ctx.said, *spoken_names(by.attacks)):
        raise Refused(NOT_DECLARED)
    target = figure(stage, fields["target"], "target")
    stage.attack(by.id, target.id, fields.get("attack"))
    ctx.used = True


ACT = Act("attack", FIELDS, DOC, apply)
