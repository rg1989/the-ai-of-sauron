"""Concentration (SRD 5.2.1, Rules Glossary): one spell at a time, a Constitution save when hurt, and it ends when
the caster goes down.

    begin(game, content, caster, sid)                  casting a Concentration spell ends the one held before
    hurt(game, content, fig, damage, rng, told)         a figure that holds Concentration and takes damage makes a
                                                       Constitution save, DC 10 or half the damage (30 at most); on
                                                       a failure the spell ends. Told as ("concentration", fig id,
                                                       {the save, "spell", "kept"}) once the change is made
    fall(game, content, fig)                           a figure that goes down (Incapacitated) loses it
"""

from game.content.model import Content
from game.rules import saves, spell_effects
from game.state.model import Figure, Game

DC_LOW, DC_TOP = 10, 30


def begin(game: Game, content: Content, caster: Figure, sid: str) -> None:
    if caster.concentrating:
        spell_effects.end_spell(game, content, caster.id, caster.concentrating)
    caster.concentrating = sid


def dc_of(damage: int) -> int:
    return min(DC_TOP, max(DC_LOW, int(damage) // 2))


def hurt(game: Game, content: Content, fig: Figure, damage: int, rng, told) -> None:
    sid = fig.concentrating
    if not sid or damage <= 0 or fig.hp <= 0:
        return
    out = saves.save(game, content, fig, "con", dc_of(damage), rng, magic=False)
    if not out["success"]:
        spell_effects.end_spell(game, content, fig.id, sid)
    told(("concentration", fig.id, {**out, "spell": sid, "kept": out["success"]}))


def fall(game: Game, content: Content, fig: Figure) -> None:
    if fig.concentrating:
        spell_effects.end_spell(game, content, fig.id, fig.concentrating)
