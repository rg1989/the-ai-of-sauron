"""The stagehand's rests (docs/heroes.md sections 3 to 5): a rest begun, a Hit Die spent, a rest ended.

    rest(stage, kind)            the state beat {"what": "rest", "rest": kind, "notes"?: ["Roman: Arcane Recovery:
                                 a level 1 slot back"]}; then a heal cue for each hero given hit points back (a
                                 long rest), one at a time
    prepare(stage, hero, spells) during a long rest: the hero's prepared spells, the quiet state beat
                                 {"what": "prepared", "who"} (game/rules/spell_rest.py)
    hit_die(stage, hero)         during a short rest: the roll of the Hit Die, then its heal cue
    end_rest(stage)              the next thing anyone does (a walk, words, an attack, travel) ends a rest: the state
                                 beat {"what": "rest", "rest": null}; nothing when nobody rests

The numbers of each hero are refreshed after the change (a level, a heal: game/rules/sheets.py).
"""

from game.rules import rest as rules
from game.rules import spell_rest
from game.rules.sheets import refresh
from game.table.refusal import refuse_if

USE = "rest"  # the heal cue's `use`: no attack's move, the board plays the light only


def rest(stage, kind: str) -> None:
    refuse_if(rules.refusal(stage.game, stage.content, kind))
    said = rules.begin(stage.game, stage.content, kind)
    notes = [f"{stage.game.figures[h].name}: {line}" for h, lines in said.items() for line in lines]
    stage.record("state", what="rest", rest=kind, **({"notes": notes} if notes else {}))
    if kind == "long":
        rules.restore(stage.game, lambda fig, gained, rose: _healed(stage, fig, gained, rose))


def _healed(stage, fig, gained: int, rose: bool) -> None:
    stage.cue("heal", who=fig.id, by=fig.id, amount=gained, use=USE, rose=rose)


def hit_die(stage, hero: str) -> None:
    fig = stage.figure(hero)
    found = rules.hit_die(stage.game, stage.content, fig, stage.rng)
    refuse_if(found)
    roll = found["roll"]
    stage.record(
        "roll",
        False,
        who=hero,
        what="heal",
        label=f"{fig.name} spends a Hit Die",
        dice=roll["rolls"],
        bonus=roll["bonus"],
        total=roll["total"],
        against="",
        ok=True,
        crit=False,
        damage=None,
        heal=found["healed"],
    )
    stage.cue("heal", who=hero, by=hero, amount=found["healed"], use=USE, rose=False)


def prepare(stage, hero: str, spells) -> None:
    fig = stage.figure(hero)
    refuse_if(spell_rest.prepare(stage.game, stage.content, fig, spells))
    refresh(stage.game, stage.content, fig)
    stage.record("state", what="prepared", who=hero)


def end_rest(stage) -> None:
    if rules.end(stage.game):
        stage.record("state", what="rest", rest=None)
