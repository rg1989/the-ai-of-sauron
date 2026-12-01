"""A seat in the snapshot (docs/contracts.md section 2): who owns it and plays it, and how the DM feels about its
player (docs/notes/patience-design.md section 5).

    seat_block(game, seat, online) -> {"id", "hero", "owner", "owner_name", "online", "played_by", "mood", "jinx"}

A seat is played by its owner while the owner is online, else by the host. `mood` is the DM's patience with that
seat's player (calm | amused | irritated | angry | fed_up: game/rules/patience.py), never its count; `jinx` the d20
rolls its hero still makes at a disadvantage after a mishap (0: none).
"""

from game.rules import patience
from game.state.model import Game, Seat


def seat_block(game: Game, seat: Seat, online: set) -> dict:
    here = seat.owner is not None and seat.owner in online
    return {
        "id": seat.id,
        "hero": seat.hero,
        "owner": seat.owner,
        "owner_name": seat.owner_name,
        "online": here,
        "played_by": seat.owner if here else game.host,
        "mood": patience.mood_of(game, seat.hero),
        "jinx": game.jinxed.get(seat.hero, 0),
    }
