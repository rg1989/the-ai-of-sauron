"""The menu's Steal (POST /api/steal {seat, target}, docs/action-panel.md section 5.2) and what the DM is told after.

    command(table, player, args)        the seat's hero steals from the target (game/table/stage_steal.py); the
                                        roll and, on a success, the give cue are published; then the job
                                        after_steal (game/table/jobs.py) has the DM tell the true outcome
    told(game, result) -> (ask, plain)  the DM's ask (an engine ask: say steps only) and the plain line code writes
                                        when the brain fails

The DM narrates the outcome and what the target does; it names nothing else as taken. The server opens no fight by
itself: a target who caught the thief only reacts in words (the players decide what follows).
"""

from game.table import stage_rest
from game.table.command_kit import actor, commit, stage_of
from game.table.errors import BAD_INPUT, Refused
from game.table.telling import NO_ACTIONS


def command(table, player, args: dict) -> None:
    hero = actor(table, player, args)
    target = str(args.get("target") or "")
    if not target:
        raise Refused(BAD_INPUT, "Steal from whom? The target is missing.")
    stage = stage_of(table)
    stage_rest.end_rest(stage)
    result = stage.steal(hero, target)
    commit(table, stage, "after_steal", hero, result)


def told(game, result: dict) -> tuple[str, list[str]]:
    thief = game.figures[result["by"]].name
    mark = game.figures[result["target"]].name
    if result["ok"]:
        ask = (
            f"{result['fact']} Tell it in one or two short lines: {thief}'s quick hands slip the {result['name']} "
            f"away and nobody notices. Do not say where it was kept. Name nothing else as taken. {NO_ACTIONS}"
        )
        return ask, [f"{thief} slips the {result['name']} away, unnoticed."]
    ask = (
        f"{result['fact']} Tell in one or two short lines what {mark} does now ({mark} may speak in a line of "
        f"their own). Nothing was taken: name nothing as stolen. {NO_ACTIONS}"
    )
    return ask, [f"{mark} catches {thief} at it!"]
