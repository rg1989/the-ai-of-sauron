"""The table's pause (docs/SPEC.md 5b, Pause; docs/contracts.md `paused` and POST /api/pause).

While any player has the game menu open in play, the whole table is paused: every screen holds its beats, its voice,
its timers and its board, and nothing a player sends happens. The players who pause are the table's, in memory
(never saved: a restart is never paused).

    pause(table, player, {on, all?}) -> {"paused"}   the command: on adds this player, off takes them out, the
                                                    host's {on: false, all: true} resumes for everyone
    refuse_while_paused(table, kind)                 every other command but ALLOWED: 409 "Roman paused the game."
    shown(table) -> None | {"by": [names]}           the snapshot's `paused`
    tick(table, online, now) -> bool                 a pausing player whose screen went away no longer pauses
    after_command(table)                             a game no longer in play is never paused

The floor's wait for screens stands still while paused (game/table/floor.py hold and release). The caller holds the
table's lock.
"""

from game.table import seats
from game.table.errors import BAD_INPUT, NOT_HOST, NOT_NOW, NOT_YOURS, Refused

# Commands that work while paused: the pause itself, a screen's heard, a name, the difficulty, the heat and the DM
# sliders (table settings: Settings is in the game menu), the host's new game (the host's Main menu leads to it; a
# new game ends the pause), and the host's saves: Save and Load are in the game menu, which pauses the table while it
# is open (game/table/saving.py).
ALLOWED = frozenset({"pause", "heard", "name", "difficulty", "heat", "style", "new", "save", "saves", "load"})
ON_OR_OFF = "Pause is on or off: true or false."
NOT_AT_TABLE = "Only a player at the table can pause the game."


class Pausers:
    """The ids of the players who pause now, in the order they paused."""

    def __init__(self):
        self._ids: list[str] = []

    def __bool__(self) -> bool:
        return bool(self._ids)

    def ids(self) -> list[str]:
        return list(self._ids)

    def add(self, who: str) -> bool:
        if who in self._ids:
            return False
        self._ids.append(who)
        return True

    def remove(self, who: str) -> bool:
        if who not in self._ids:
            return False
        self._ids.remove(who)
        return True

    def keep(self, alive: set) -> bool:
        """Only the players in `alive` go on pausing. True when someone was dropped."""
        kept = [who for who in self._ids if who in alive]
        changed = kept != self._ids
        self._ids = kept
        return changed


def pause(table, player, args: dict) -> dict:
    on = args.get("on")
    if not isinstance(on, bool):
        raise Refused(BAD_INPUT, ON_OR_OFF)
    if table.game.phase != "play":
        return {"paused": None}
    if on:
        _may_pause(table, player.id)
        changed = table.pausers.add(player.id)
    elif args.get("all"):
        if not seats.is_host(table.game, player.id):
            raise Refused(NOT_YOURS, NOT_HOST)
        changed = table.pausers.keep(set())
    else:
        changed = table.pausers.remove(player.id)
    if changed:
        _settle(table)
    return {"paused": shown(table)}


def _may_pause(table, who: str) -> None:
    """A seat's owner or the host; one who only watches pauses only their own screen."""
    if seats.is_host(table.game, who) or any(seat.owner == who for seat in table.game.seats):
        return
    raise Refused(NOT_YOURS, NOT_AT_TABLE)


def _settle(table) -> None:
    """The pause began, changed or ended: the floor's wait holds or goes on, and every screen hears it."""
    now = table.clock()
    if table.pausers:
        table.floor.hold(now)
    else:
        table.floor.release(now)
    table.publish_state()


def refuse_while_paused(table, kind: str) -> None:
    if kind in ALLOWED or table.game.phase != "play" or not table.pausers:
        return
    raise Refused(NOT_NOW, f"{_listed(_names(table))} paused the game.")


def shown(table) -> dict | None:
    if table.game.phase != "play" or not table.pausers:
        return None
    return {"by": _names(table)}


def tick(table, online: set, now: float) -> bool:
    """A pausing player whose screen went away (presence) no longer pauses. True when that changed the pause."""
    alive = online if table.game.phase == "play" else set()
    if not table.pausers.keep(alive):
        return False
    if not table.pausers:
        table.floor.release(now)
    return True


def after_command(table) -> None:
    """A command took the game out of play (a new game): nobody pauses any more."""
    if table.game.phase != "play" and table.pausers:
        table.pausers.keep(set())
        table.floor.release(table.clock())


def _names(table) -> list[str]:
    return [_name_of(table, who) for who in table.pausers.ids()]


def _name_of(table, who: str) -> str:
    name = table.clients.name(who)
    if name:
        return name
    for seat in table.game.seats:
        if seat.owner == who and seat.owner_name:
            return seat.owner_name
    return "A player"


def _listed(names: list[str]) -> str:
    if len(names) == 1:
        return names[0]
    return f"{', '.join(names[:-1])} and {names[-1]}"
