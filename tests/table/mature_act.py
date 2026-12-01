"""A mature act made in the test (package H, docs/notes/mature.md): the real Dappled Downs rated "mature", with two
people who can be courted, so the mature setting is proved on real zones and people without writing an act into
content/. Nothing here changes the loaded content: each call is a new frozen Content.

    MAPLE, MAYOR                         their romances (Maple is jealous of the mayor)
    mature_content(**changes) -> Content the real content rated mature, Maple and the mayor courted
    mature_stage(rng=None, heroes=None, **changes) -> Stagehand    Roman and Nina by Maple's stall (MARKET), where
                                                                     they see Maple and the mayor
"""

from dataclasses import replace

from game.table.stagehand import Stagehand
from tests.table.real_world import real_content, real_game

CARD = "interlude-inn-room"
MARKET = {"roman": "W23", "nina": "V22"}  # both see Maple (X24) and the mayor (V17)
MAPLE = {
    "draws": "someone who praises her baking and means it",
    "pace": "steady",
    "refuses": "being hurried",
    "jealous_of": ["mayor"],
    "card": CARD,
}
MAYOR = {"draws": "a good speech", "pace": "slow", "refuses": "rudeness", "jealous_of": [], "card": "interlude-hall"}


def mature_content(**changes):
    content = real_content()
    people = dict(content.act.people)
    people["maple"] = replace(people["maple"], romance=MAPLE)
    people["mayor"] = replace(people["mayor"], romance=MAYOR)
    adult = {**(content.act.style or {}), "adult": 3}  # an act rated for adults starts its scenes Veiled
    fields = {"rating": "mature", "people": people, "style": adult, **changes}
    return replace(content, act=replace(content.act, **fields))


def mature_stage(rng=None, heroes=None, **changes) -> Stagehand:
    return Stagehand(real_game(heroes or MARKET), mature_content(**changes), rng)
