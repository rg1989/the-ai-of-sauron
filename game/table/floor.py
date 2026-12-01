"""The floor: who may act now (SPEC section 5), shown in every snapshot as {"open", "why", "busy"}.

Closed while the DM thinks, a cutscene plays or a creature takes its turn. After a reply it stays closed until
every online owner's screen has played the reply's last beat (POST /api/heard), or WAIT seconds past the reply's
voiced length, so every screen shows the same moment when it opens. While the table is paused (hold, docs/SPEC.md
5b) that deadline does not run out; release pushes it by the time paused. Pure: the caller holds the table lock and
passes the time in.
"""

from dataclasses import dataclass, field

from game.state.model import Game

WAIT = 30.0  # seconds past the voiced length before a silent screen is no longer waited for
DM_THINKING = "The DM is thinking."
WHY = {
    "dm": DM_THINKING,
    "cutscene": "A scene is playing.",
    "turn": "A creature is taking its turn.",
}


@dataclass
class _Wait:
    last_seq: int
    owners: dict[str, str]  # player id -> name, the screens waited for
    deadline: float
    started: float  # when the wait began: a hold before it pushes the deadline only from here


@dataclass
class Floor:
    reason: str | None = None  # dm | cutscene | turn | screens; None: open
    why: str | None = None
    who: str | None = None  # while the DM thinks: the figure it answers (game/table/addressed.py), None: the DM
    wait: _Wait | None = None
    heard_by: dict[str, int] = field(default_factory=dict)  # player id -> the last seq their screen played
    held_at: float | None = None  # the table paused at this time: the wait's deadline stands still

    def busy(self, reason: str, why: str | None = None, who: str | None = None) -> None:
        """Close the floor: "dm", "cutscene" or "turn" (give the creature's why). Drops any wait for screens. `who`:
        the figure the DM answers while it thinks (its typing bubble)."""
        self.reason = reason
        self.why = why or WHY.get(reason, DM_THINKING)
        self.who = who if reason == "dm" else None
        self.wait = None

    def open(self) -> None:
        self.reason = None
        self.why = None
        self.who = None
        self.wait = None

    def reply_done(self, last_seq: int, voiced_ms: int, owners_online: dict[str, str], now: float) -> None:
        """A reply is committed: wait for these screens (id -> name) to play beat `last_seq`."""
        deadline = now + voiced_ms / 1000 + WAIT
        self.wait = _Wait(last_seq, dict(owners_online), deadline, now)
        self.reason = "screens"
        self.tick(now)

    def hold(self, now: float) -> None:
        """The table paused: the deadline of a wait for screens stands still until release."""
        if self.held_at is None:
            self.held_at = now

    def release(self, now: float) -> None:
        """The table goes on: a wait's deadline is pushed by the time it was held."""
        if self.held_at is None:
            return
        if self.wait is not None:
            self.wait.deadline += now - max(self.held_at, self.wait.started)
        self.held_at = None

    def heard(self, who: str, seq: int, now: float) -> bool:
        """This player's screen has played beat `seq`. True when that opened the floor."""
        self.heard_by[who] = max(seq, self.heard_by.get(who, 0))
        return self.tick(now)

    def tick(self, now: float, online=None) -> bool:
        """Open the floor when every screen waited for has heard, or at the deadline. True when it just opened.
        `online` (player ids): a screen that is no longer online is no longer waited for."""
        if self.wait is None:
            return False
        if online is not None:
            self.wait.owners = {who: name for who, name in self.wait.owners.items() if who in online}
        if self._pending() and (self.held_at is not None or now < self.wait.deadline):
            self.why = _waiting_for(self._pending())
            return False
        self.open()
        return True

    def view(self) -> dict:
        shown = {"open": self.reason is None, "why": self.why, "busy": self.reason}
        if self.reason == "dm" and self.who:
            shown["who"] = self.who  # the figure the DM answers: its typing bubble (web/js/ui/thinking.js)
        if self.reason == "screens" and self.wait is not None:
            shown["waiting"] = self._pending_ids()  # a screen still playing says so itself (ui/composer.js)
        return shown

    def refusal(self, game: Game, seat_id: int) -> str | None:
        """Why this seat may not act now, or None. Ownership is game/table/seats.py's may_act."""
        if self.reason is not None:
            return self.why
        if game.fight is None:
            return None
        seat = next((s for s in game.seats if s.id == seat_id), None)
        current = game.fight.current
        if seat is not None and seat.hero == current:
            return None
        figure = game.figures.get(current)
        return f"It is {figure.name if figure else current}'s turn."

    def _pending(self) -> list[str]:
        wait = self.wait
        return [name for who, name in wait.owners.items() if self.heard_by.get(who, 0) < wait.last_seq]

    def _pending_ids(self) -> list[str]:
        wait = self.wait
        return [who for who in wait.owners if self.heard_by.get(who, 0) < wait.last_seq]


def _waiting_for(names: list[str]) -> str:
    """Owner, 2026-11-22: "Waiting for Nina's screen" read as nonsense; the player waits for the others to hear."""
    if len(names) == 1:
        return f"Not yet: {names[0]} is still listening."
    return f"Not yet: {', '.join(names[:-1])} and {names[-1]} are still listening."
