"""What every screen sees of the table (docs/contracts.md section 2): the game's snapshot (game/state/view.py) with
what only the table knows.

    view(table, game) -> dict   the snapshot of `game` (the table's or a job's copy)

On top of the game's own snapshot: the zone's name, `ready` (the lobby's hero cards), `players` (who is at the
table), `campaign` ({id, name}; None in the menu), `campaigns` (the story cards of every campaign the table holds,
in every phase: the host's title offers New Adventure in play too), `invite` (where friends join; only in a
multiplayer lobby, else None) and `paused` (who has the game menu open in play: {"by": [names]}, else None;
game/table/pausing.py), and `last_save` (in the menu: the newest save, which the title's Continue loads; after a
restart that is the game that was in play, game/table/slots.py; else None).
"""

from game.state.view import snapshot
from game.table import campaigns, pausing, slots
from game.table.players import players_of
from game.table.setup import lobby_heroes


def view(table, game) -> dict:
    content = table.content
    online = table.online_ids()
    shown = snapshot(game, content, table.floor.view(), online)
    zone = content.zones.get(game.zone)
    if zone is not None:
        shown["map"]["name"] = zone.name
    names = {who: table.clients.name(who) for who in table.clients.ids()}
    if game.phase == "lobby":
        shown["ready"] = lobby_heroes(game, content, names)
    shown["players"] = players_of(game, names, set(online))
    shown["campaign"] = campaigns.of("" if game.phase == "menu" else game.act, table.contents)
    shown["campaigns"] = campaigns.listed(table.contents)
    shown["invite"] = dict(table.invite) if game.phase == "lobby" and game.mode == "multiplayer" else None
    shown["paused"] = pausing.shown(table)
    shown["last_save"] = slots.newest(table.saves) if game.phase == "menu" else None  # the title's Continue
    return shown
