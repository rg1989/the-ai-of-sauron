"""Seats and who plays them (SPEC section 5). Players take ready heroes in the lobby; a player may own several
seats; a seat whose owner has been away for the clients' grace is played by the host, and the host may act for it.
In a solo game only the host takes heroes; anyone else watches (SPEC section 5b).

Pure functions over the Game; the caller holds the table lock and passes the time in.
"""

from game.state.model import Game, Seat
from game.table.clients import Clients
from game.table.errors import BAD_INPUT, NOT_HOST, NOT_NOW, NOT_YOURS, Refused
from game.table.identity import HOST, NO_ID

NOT_YOUR_HERO = "That is not your hero."
BEGUN = "The story has begun: its heroes stay."
NO_STORY = "No story is chosen yet: the host is choosing one."
SOLO = "This is a solo game: only the host takes heroes. You can watch."


def is_host(game: Game, who: str) -> bool:
    """This Mac is always a host; else the player the game names as its host."""
    if not who:
        return False
    return who == HOST or who == game.host


def host_only(game: Game, who: str) -> None:
    if not is_host(game, who):
        raise Refused(NOT_YOURS, NOT_HOST)


def claim(game: Game, content, who: str, hero_id: str, name: str = "") -> Seat:
    """Give this player a new seat with a ready hero of the act. `content` needs `act.ready_heroes`."""
    if not who:
        raise Refused(NOT_YOURS, NO_ID)
    if game.phase == "menu":
        raise Refused(NOT_NOW, NO_STORY)
    if game.phase != "lobby":
        raise Refused(NOT_NOW, BEGUN)
    if game.mode == "solo" and not is_host(game, who):
        raise Refused(NOT_YOURS, SOLO)
    if hero_id not in content.act.ready_heroes:
        raise Refused(BAD_INPUT, "There is no such hero to take.")
    if game.seat_of(hero_id):
        raise Refused(NOT_NOW, "Someone has taken that hero.")
    seat = Seat(id=_next_id(game), hero=hero_id, owner=who, owner_name=name[:24])
    game.seats.append(seat)
    return seat


def unclaim(game: Game, who: str, seat_id: int) -> Seat:
    """Free a seat in the lobby: its owner or the host may. Returns the seat taken away."""
    seat = _find(game, seat_id)
    if game.phase != "lobby":
        raise Refused(NOT_NOW, BEGUN)
    if seat.owner != who and not is_host(game, who):
        raise Refused(NOT_YOURS, NOT_YOUR_HERO)
    game.seats.remove(seat)
    return seat


def played_by(game: Game, clients: Clients, seat: Seat, now: float) -> str:
    """Who plays this seat now: its owner while online, else the host."""
    if seat.owner and clients.online(seat.owner, now):
        return seat.owner
    return game.host or HOST


def may_act(game: Game, clients: Clients, who: str, seat_id: int, now: float) -> None:
    """Raises Refused unless this player may act for the seat: its owner, or the host while the owner is away.
    Turns and the floor are not looked at here (game/table/floor.py)."""
    seat = _find(game, seat_id)
    if who and seat.owner == who:
        return
    if is_host(game, who) and played_by(game, clients, seat, now) != seat.owner:
        return
    raise Refused(NOT_YOURS, NOT_YOUR_HERO)


def _find(game: Game, seat_id: int) -> Seat:
    for seat in game.seats:
        if seat.id == seat_id:
            return seat
    raise Refused(BAD_INPUT, "There is no such seat.")


def _next_id(game: Game) -> int:
    return max((s.id for s in game.seats), default=0) + 1


def carry_owners(old: Game, new: Game) -> None:
    """What commands change while a job runs, kept in the job's older copy: the host, the owners' names, the
    table's difficulty, a mature act's heat and who agreed to it, the DM sliders."""
    new.host = old.host
    new.difficulty = old.difficulty
    new.heat = old.heat
    new.style = dict(old.style)
    new.agreed = list(old.agreed)
    names = {seat.id: seat.owner_name for seat in old.seats}
    for seat in new.seats:
        if seat.id in names:
            seat.owner_name = names[seat.id]
