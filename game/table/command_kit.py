"""What every seat command does first and last (moved out of game/table/commands.py, used by the commands in their
own files too, such as game/table/sneak.py).

    stage_of(table) -> Stagehand                  a stagehand on a deep copy of the table's game
    commit(table, stage, job=None, *args, reason="dm") -> beats
                                                  publish the copy; with a job, close the floor and hand it over
    seat_id(args) -> int, cell_of(value) -> (x, y)
    owned_hero(table, player, args) -> hero id    the seat's hero, in play, the player's own (403)
    actor(table, player, args) -> hero id         and the floor open for it (409)
"""

import copy

from game.table import seats
from game.table.errors import BAD_INPUT, NOT_NOW, Refused
from game.table.stagehand import Stagehand

NOT_BEGUN = "The story has not begun yet."


def stage_of(table) -> Stagehand:
    return Stagehand(copy.deepcopy(table.game), table.content, table.rng, table.view)


def commit(table, stage: Stagehand, job: str | None = None, *args, reason: str = "dm", who=None) -> list[dict]:
    """Publish the copy. With a job, the floor closes first, so no snapshot of this batch shows it open; if the
    publish fails the floor opens again (no job will open it). `who`: the figure the DM answers (its typing bubble)."""
    if job is not None:
        table.floor.busy(reason, who=who)
    try:
        beats = table.publish(stage.take(), stage.game)
    except Exception:
        table.floor.open()
        raise
    if job is not None:
        table.director.add(job, *args)
    return beats


def seat_id(args: dict) -> int:
    try:
        return int(args["seat"])
    except (KeyError, TypeError, ValueError):
        raise Refused(BAD_INPUT, "Which hero? The seat is missing.") from None


def cell_of(value) -> tuple[int, int]:
    try:
        x, y = value
        return int(x), int(y)
    except (TypeError, ValueError):
        raise Refused(BAD_INPUT, "A cell is [x, y].") from None


def owned_hero(table, player, args: dict) -> str:
    """The hero of the seat the player may act for, in play (403 when it is not theirs)."""
    if table.game.phase != "play":
        raise Refused(NOT_NOW, NOT_BEGUN)
    seat = seat_id(args)
    seats.may_act(table.game, table.clients, player.id, seat, table.clock())
    return next(s.hero for s in table.game.seats if s.id == seat)


def actor(table, player, args: dict) -> str:
    """The hero of a seat that may act now: the owner's, with the floor open and, in a fight, on its turn."""
    hero = owned_hero(table, player, args)
    why = table.floor.refusal(table.game, seat_id(args))
    if why:
        raise Refused(NOT_NOW, why)
    return hero
