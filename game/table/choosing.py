"""Choosing a game (docs/SPEC.md section 5b): the host starts a campaign in a mode, or goes back to the menu.

    new(table, player, {campaign, mode})   host only (403); an unknown or missing campaign or mode is 400. A fresh
                                           lobby of that campaign in that mode, from the menu, a lobby or a game in
                                           play; it keeps the table's difficulty and its host, and the
                                           table plays with that campaign's content (Table.content)
    menu(table, player, {})                host only (403); from a lobby back to the menu (no figures, no seats);
                                           refused in play (409: the game in play stays, the page's title offers
                                           Continue); in the menu nothing changes

Either way the table changes game: a job of the old one publishes nothing (generation), its queued voices stop,
the beats' log is forgotten, the floor opens, the new game is saved and every screen gets one state beat. Its v goes
on from the old one's, so an open screen takes it (LESSONS R24).
"""

from game.table import campaigns, seats, setup, slots
from game.table.errors import BAD_INPUT, NOT_NOW, Refused

MODES = ("solo", "multiplayer")
NO_MODE = "A game is solo or multiplayer."
IN_PLAY = "The story is under way: start a new adventure instead."


def new(table, player, args: dict) -> None:
    seats.host_only(table.game, player.id)
    campaign = campaigns.chosen(table.contents, str(args.get("campaign") or ""))
    mode = str(args.get("mode") or "")
    if mode not in MODES:
        raise Refused(BAD_INPUT, NO_MODE)
    game_id = table.game_ids()
    if game_id == table.game.id:
        game_id = f"{game_id}-{table.generation + 1}"
    content = table.contents[campaign]
    keep_old(table)  # the game in play is kept as a save, never destroyed (game/table/slots.py)
    change_to(table, setup.new_game(content, game_id, mode), content)


def menu(table, player, args: dict) -> None:
    seats.host_only(table.game, player.id)
    old = table.game
    if old.phase == "play":
        raise Refused(NOT_NOW, IN_PLAY)
    if old.phase == "menu":
        return
    change_to(table, setup.menu_game(old.difficulty))


def keep_old(table) -> None:
    """A game in play is kept as a save before another game takes the table (game/table/slots.py)."""
    if table.game.phase == "play":
        slots.write(table.saves, table.game, table.content)


def change_to(table, game, content=None) -> None:
    """The table plays `game`; with `content` (a new game's campaign), the table plays with that content from now."""
    old = table.game
    table.generation += 1
    if content is not None:
        table.content = content
    if table.speaker is not None:
        table.speaker.drop(old.id)
    game.host = old.host
    game.difficulty = old.difficulty  # the table's level is the host's choice: a new game keeps it
    game.v = old.v + 1  # an open screen keeps the state with the highest v: the new game must be newer
    table.game = game
    table.beats.reset()
    table.end_pending = None
    table.floor.open()
    table.publish_state()
