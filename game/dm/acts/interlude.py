"""interlude {hero, with, card?}: an intimate scene of a mature act. The page holds the card (art/cutscenes/<act>/
<card>.jpg) full screen while the say lines after it in the same reply play, then returns to the board; the music
is the romance theme (game/state/mature_view.py). game/table/stage_romance.py opens it; game/dm/turn.py closes it at
the end of the reply. Only in a mature act, outside a fight, for the hero whose player spoke, with people standing
here who are lover with that hero (never another hero); refused when the player's words refuse the scene
or the person (game/dm/acts/refusal_words.py: "no", "stop", "I pull away"; not a passing "no teeth").
"""

from game.dm.acts.base import Act, Ctx, Field, figure, hero_of_player
from game.dm.acts.refusal_words import refuses
from game.table import stage_romance
from game.table.refusal import Refused

FIELDS = (
    Field("hero", "a hero's figure id"),
    Field("with", "the people of the scene: their figure ids", kind="list"),
    Field("card", "an interlude card id (THE ROMANCES; none: the first person's)", required=False),
)
DOC = (
    'an intimate scene: your lines after it play over its card; with is a list ("with": ["<id>"]) of the people '
    "here who are lover with the hero."
)
SAID_NO = "The player said no: open no interlude; end the scene at once, without comment."


def apply(stage, fields: dict, ctx: Ctx) -> None:
    if ctx.said and refuses(ctx.said):
        raise Refused(SAID_NO)
    hero = stage.game.figures.get(str(fields["hero"]))
    if hero is not None:
        hero_of_player(stage, hero, ctx, "has an interlude")
    named = fields["with"] if isinstance(fields["with"], list) else [fields["with"]]
    if not named:
        raise Refused("with names the people of the interlude: their ids from the BOARD.")
    people = [figure(stage, str(pid), "with") for pid in named]
    card = str(fields["card"]) if fields.get("card") else None
    stage_romance.open_interlude(stage, str(fields["hero"]), people, card)


ACT = Act("interlude", FIELDS, DOC, apply)
