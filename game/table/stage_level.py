"""The stagehand's levels (docs/heroes.md sections 3 and 4): the level-ups a milestone gives, and the picks answered.

    level_ups(stage) -> int            every hero whose next level is due goes up one level: a level_up cue each
                                       (`who`, `level`, `gains`, `picks`: true when choices wait), with the hit points
                                       it brings added at once. Returns how many
    answer(stage, hero, answers)       the hero's pending picks answered (the level command): the quiet level_picks
                                       beat, then the next level when the milestone gives one more

The derived numbers go onto the figure after each change (game/rules/sheets.py refresh). Only outside a fight.
"""

import copy

from game.rules import levels, picks
from game.rules.sheets import refresh
from game.table.refusal import Refused, refuse_if


def sheet_for(stage, hero: str) -> dict:
    """The hero's sheet in the game (a copy of the content's for a game made before sheets)."""
    game = stage.game
    if hero not in game.sheets and hero in stage.content.heroes:
        game.sheets[hero] = copy.deepcopy(stage.content.heroes[hero])
    sheet = game.sheets.get(hero)
    if sheet is None:
        raise Refused(
            f"{stage.game.figures[hero].name if hero in stage.game.figures else 'That one'} has no character sheet."
        )
    return sheet


def level_ups(stage) -> int:
    game = stage.game
    if game.fight is not None or not stage.content.rules:
        return 0
    count = 0
    for fig in sorted(game.heroes(), key=lambda f: (f.seat is None, f.seat or 0, f.id)):
        if fig.id not in game.sheets and fig.id not in stage.content.heroes:
            continue
        sheet = sheet_for(stage, fig.id)
        if levels.due(game, stage.content, sheet):
            _one(stage, fig, sheet)
            count += 1
    return count


def _one(stage, fig, sheet: dict) -> None:
    found = levels.level_up(sheet, stage.content)
    _refresh_keeping_wounds(stage, fig)
    picks_wait = found["pending"] is not None
    stage.cue("level_up", who=fig.id, level=found["level"], gains=found["gains"], picks=picks_wait)


def _refresh_keeping_wounds(stage, fig) -> None:
    """The new numbers onto the figure; hit points gained raise its hit points as much (a hero who is down
    stays down)."""
    before = fig.max_hp
    refresh(stage.game, stage.content, fig)
    if fig.hp > 0:
        fig.hp = min(fig.max_hp, fig.hp + max(0, fig.max_hp - before))


def answer(stage, hero: str, answers) -> None:
    fig = stage.figure(hero)
    if stage.game.fight is not None:
        raise Refused("Not in a fight: level-up choices are made once it is over.")
    sheet = sheet_for(stage, hero)
    refuse_if(picks.answer(sheet, stage.content, answers))
    _refresh_keeping_wounds(stage, fig)
    stage.record("state", what="level_picks", who=hero)
    if levels.due(stage.game, stage.content, sheet):
        _one(stage, fig, sheet)
