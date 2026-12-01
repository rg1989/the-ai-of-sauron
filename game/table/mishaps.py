"""Mishaps: the penalties of the DM's patience (docs/notes/patience-design.md section 3). Code decides and applies
them; the DM only tells them, as an accident of the story (game/dm/prompt_patience.py).

    land(stage, hero) -> kind | None     the next kind for this hero that can land now, applied and recorded

The kinds come in turn for each hero (game/rules/patience.py KINDS, `Game.mishaps` counts them), starting again
after the last; a kind that cannot land now gives way to the next one:

    cold    everyone in the party's sight who is not a hero likes the party one step less (Figure.feels: no view
            counts as neutral); a `feels` quiet beat each. Cannot land with nobody in sight to cool.
    jinx    the hero's next JINX_ROLLS d20 rolls at a disadvantage (game/rules/jinx.py). Cannot land while a whole
            jinx is still waiting.
    hurt    the hero loses a tenth of max HP (at least 1), never below 1 HP: a `hit` cue with `"mishap": true`.
            Cannot land on a hero at 1 HP or down.

There is no `coins`: heroes hold no coins in this game. Each mishap ends with the state beat `mishap` (`hero`,
`mishap`: the kind) whose note every screen shows: what happened to whom, and for how long.
"""

from game.rules import patience, sight
from game.rules.board import standing
from game.table.feelings import NEUTRAL

NOTES = {
    "cold": "{hero}'s mishap: the people here think less of the party",
    "jinx": "{hero}'s mishap: bad luck on the next {rolls} rolls",
    "hurt": "{hero}'s mishap: hurt, {lost} HP lost",
}


def land(stage, hero: str) -> str | None:
    game = stage.game
    had = game.mishaps.get(hero, 0)
    kinds = patience.KINDS
    for step in range(len(kinds)):
        kind = kinds[(had + step) % len(kinds)]
        words = LANDS[kind](stage, hero)
        if words is not None:
            game.mishaps[hero] = had + step + 1
            note = NOTES[kind].format(hero=game.figures[hero].name, **words)
            stage.record("state", what="mishap", hero=hero, mishap=kind, notes=[note])
            return kind
    return None


def _cold(stage, hero: str) -> dict | None:
    game = stage.game
    shown = sight.in_sight(game, stage.content)
    cooled = [
        f
        for f in game.here()
        if f.side != "hero" and standing(f) and f.id in shown and (f.feels is None or f.feels > 0)
    ]
    for fig in cooled:
        fig.feels = (NEUTRAL if fig.feels is None else fig.feels) - 1
        stage.record("state", what="feels", who=fig.id, feels=fig.feels)
    return {} if cooled else None


def _jinx(stage, hero: str) -> dict | None:
    jinxed = stage.game.jinxed
    if jinxed.get(hero, 0) >= patience.JINX_ROLLS:
        return None
    jinxed[hero] = patience.JINX_ROLLS
    return {"rolls": patience.JINX_ROLLS}


def _hurt(stage, hero: str) -> dict | None:
    fig = stage.game.figures[hero]
    lost = min(max(1, fig.max_hp // patience.HURT_SHARE), fig.hp - 1)
    if fig.down or lost < 1:
        return None
    fig.hp -= lost
    stage.cue("hit", who=hero, use="unarmed", damage=lost, mishap=True)
    return {"lost": lost}


LANDS = {"cold": _cold, "jinx": _jinx, "hurt": _hurt}
