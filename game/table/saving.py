"""The host's saves (owner, 2026-11-22): Save and Load in the game menu, the Load screen of the title (game/table/
slots.py keeps the files).

    save(table, player, {}) -> {"slot": meta}          host only (403); only a game in play (409)
    saves(table, player, {}) -> {"groups": [...]}      the saves by character, newest first
    load(table, player, {slot}) -> {"slot": id}        host only (403); an unknown save is 400. The saved game is the
                                                       table's game from now, with its story's content; in a solo game
                                                       every seat is the host's. A scene it was in plays again.

The game in play when Load is pressed is not lost: it is saved first, as a new adventure saves it.
"""

import logging

from game.table import choosing, saved, seats, slots
from game.table.errors import BAD_INPUT, NOT_NOW, Refused

log = logging.getLogger("game.table.saving")

NOTHING = "Start a game first: there is nothing to save yet."
UNKNOWN_STORY = "That save is of a story this table does not have."


def save(table, player, args: dict) -> dict:
    seats.host_only(table.game, player.id)
    if table.game.phase != "play":
        raise Refused(NOT_NOW, NOTHING)
    return {"slot": slots.write(table.saves, table.game, table.content)}


def saves(table, player, args: dict) -> dict:
    return {"groups": slots.listing(table.saves)}


def load(table, player, args: dict) -> dict:
    seats.host_only(table.game, player.id)
    slot = str(args.get("slot") or "")
    game = slots.read(table.saves, slot)
    content = table.contents.get(game.act)
    if content is None:
        raise Refused(BAD_INPUT, UNKNOWN_STORY)
    choosing.keep_old(table)
    if game.mode == "solo":
        for seat in game.seats:
            seat.owner, seat.owner_name = player.id, table.clients.name(player.id) or seat.owner_name
    interrupted, game.cutscene = game.cutscene, None
    choosing.change_to(table, game, content)
    scene = saved.unfinished_scene(game, content, interrupted)
    if scene is not None:
        table.run("play_scene", "cutscene", scene.id)
    log.info("loaded the save %s (%s)", slot, game.id)
    return {"slot": slot}
