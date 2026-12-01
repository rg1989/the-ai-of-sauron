"""The lobby's commands (docs/integration.md section 3): names, taking and leaving heroes, and Begin.

    name(table, player, {name})     claim(table, player, {hero}) -> {"seat"}     unclaim(table, player, {seat})
    hero_name(table, player, {seat, name})   the seat's owner names the hero (a character of its own, with its own
                                    saves: game/table/slots.py); an empty name gives the hero's own back
    begin(table, player, {})        host only; a hero taken and every seat's owner online (a mature act asks no
                                    agreement: the owner, 2026-11-22, "assume we're all adults")

The caller (game/table/commands.py run) holds the table's lock. Who may take a hero (the lobby only; in a solo game
only the host) is game/table/seats.py claim.
"""

from game.table import seats, setup
from game.table.errors import BAD_INPUT, NOT_NOW, NOT_YOURS, Refused


def _seat_id(args: dict) -> int:
    try:
        return int(args["seat"])
    except (KeyError, TypeError, ValueError):
        raise Refused(BAD_INPUT, "Which hero? The seat is missing.") from None


def name(table, player, args: dict) -> None:
    given = " ".join(str(args.get("name", "")).split())[:24]
    if not given:
        raise Refused(BAD_INPUT, "A name, please.")
    table.clients.set_name(player.id, given)
    for seat in table.game.seats:
        if seat.owner == player.id:
            seat.owner_name = given
    table.publish_state()


def claim(table, player, args: dict) -> dict:
    who = table.clients.name(player.id) or player.name
    seat = seats.claim(table.game, table.content, player.id, str(args.get("hero", "")), who)
    if table.game.host is None:
        table.game.host = player.id
    table.publish_state()
    return {"seat": seat.id}


def hero_name(table, player, args: dict) -> None:
    seat = next((s for s in table.game.seats if s.id == _seat_id(args)), None)
    if seat is None:
        raise Refused(BAD_INPUT, "There is no such seat.")
    if table.game.phase != "lobby":
        raise Refused(NOT_NOW, seats.BEGUN)
    if seat.owner != player.id:
        raise Refused(NOT_YOURS, seats.NOT_YOUR_HERO)
    seat.hero_name = " ".join(str(args.get("name", "")).split())[:24]
    table.publish_state()


def unclaim(table, player, args: dict) -> None:
    seats.unclaim(table.game, player.id, _seat_id(args))
    table.publish_state()


def begin(table, player, args: dict) -> None:
    seats.host_only(table.game, player.id)
    game = table.game
    if game.phase == "menu":
        raise Refused(NOT_NOW, seats.NO_STORY)
    if game.phase != "lobby":
        raise Refused(NOT_NOW, seats.BEGUN)
    if not game.seats:
        raise Refused(NOT_NOW, "Take a hero first.")
    away = [s.owner_name or s.owner for s in game.seats if not table.clients.online(s.owner, table.clock())]
    if away:
        raise Refused(NOT_NOW, f"Waiting for {', '.join(away)} to come back.")
    setup.begin(game, table.content)
    table.run("open_game", "dm")
    table.publish_state()
