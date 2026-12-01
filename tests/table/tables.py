"""A real table on the real content for the table, command, director and slice tests.

- `Echo`: a FakeBrain that answers a player's message by the words in it (`when`), else the next scripted reply,
  else a plain narrator line. Every call is recorded. No network.
- `Clock`: a clock that moves only when a test moves it.
- `make_table(tmp_path, ..., mode="multiplayer")`: the Table with a silent Speaker, saves under tmp_path, no ticker,
  a fixed game id. A server starts in the menu (docs/SPEC.md section 5b); unless it continues a game in play, the
  host then makes a game of the Runaway Bestiary in `mode` (None: it stays in the menu).
- `Screens`: two players (the host on this Mac, a guest) with their event streams: run a command, wait for the
  director, report every beat as heard, and keep every beat each screen received.
"""

import copy
import queue
import random

from game.dm.fake import FakeBrain
from game.table.identity import Player
from game.table.table import Table
from game.voice.engines import SilentEngine
from game.voice.speaker import Speaker
from tests.table.real_world import real_content

HOST = Player("host", "")
GUEST = Player("guest-1", "")
STORY = "runaway-bestiary"
SETTLES = {"steps": [{"say": {"by": "narrator", "text": "The dust settles.", "mood": "calm"}}], "uses_action": False}


def say(by: str, text: str, mood: str = "") -> dict:
    return {"say": {"by": by, "text": text, "mood": mood}}


def do(act: str, **fields) -> dict:
    return {"do": {"act": act, **fields}}


def reply(*steps, uses_action: bool = False) -> dict:
    return {"steps": list(steps), "uses_action": uses_action}


def said_in(user: str) -> str:
    """The player's message in a turn prompt ("NOW: Roman (player 1) says: ..."), or ""."""
    for line in user.splitlines():
        if line.startswith("NOW: ") and " says: " in line:
            return line.split(" says: ", 1)[1]
    return ""


class Echo(FakeBrain):
    def __init__(self, *replies, when: dict | None = None):
        super().__init__(*replies)
        self.when = dict(when or {})
        self.last: dict = {}

    def reply(self, system: str, user: str, room: int = 0) -> dict:
        self.calls.append((system, user))
        self.rooms.append(room)  # a mature act's interlude turn asks for a longer reply (game/dm/reply_room.py)
        said = said_in(user)
        for words, answer in self.when.items():
            if said and words in said:
                return _answered(answer)
        if self.replies:
            return _answered(self.replies.pop(0))
        return copy.deepcopy(SETTLES)


def _answered(answer):
    if isinstance(answer, BaseException):
        raise answer
    return copy.deepcopy(answer)


class Clock:
    def __init__(self, now: float = 1000.0):
        self.now = now

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def make_table(tmp_path, brain=None, rng=None, clock=None, hear=None, mode: str | None = "multiplayer") -> Table:
    content = real_content()
    saves = tmp_path / "saves"
    speaker = Speaker(SilentEngine(), content.voices, saves)
    table = Table(
        content,
        brain if brain is not None else Echo(),
        speaker,
        saves,
        clock=clock or Clock(),
        rng=rng or random.Random(3),
        game_ids=lambda: "g-test",
        hear=hear,
        ticker=False,
    )
    if mode is not None and table.game.phase != "play":
        table.command(HOST, "new", {"campaign": STORY, "mode": mode})
    return table


def close(table: Table) -> None:
    table.stop()
    table.speaker.close(5)


class Screens:
    """The host's and the guest's screens on one table."""

    def __init__(self, table: Table):
        self.table = table
        self.players = {"host": HOST, "guest": GUEST}
        self.queues = {name: table.subscribe(p) for name, p in self.players.items()}
        self.beats: dict[str, list[dict]] = {name: [] for name in self.players}

    def do(self, who: str, kind: str, **args) -> dict:
        """Run a command as the host or the guest, wait for the director, and play every beat on both screens."""
        result = self.table.command(self.players[who], kind, args)
        self.settle()
        return result

    def settle(self, timeout: float = 30.0) -> None:
        assert self.table.idle(timeout), "the director did not finish its jobs"
        self.drain()
        for player in self.players.values():
            self.table.command(player, "heard", {"seq": self.table.beats.last_seq()})
        self.drain()

    def drain(self) -> None:
        for name, q in self.queues.items():
            while True:
                try:
                    beat = q.get_nowait()
                except queue.Empty:
                    break
                if beat is not None:
                    self.beats[name].append(beat)

    def lobby(self, heroes=("roman", "nina")) -> None:
        """Both take a hero (the host the first, the guest the second) and the host begins. From the menu the host
        first makes a multiplayer game of the Runaway Bestiary."""
        if self.table.game.phase == "menu":
            self.do("host", "new", campaign=STORY, mode="multiplayer")
        self.do("host", "name", name="Roman")
        self.do("guest", "name", name="Nina")
        self.do("host", "claim", hero=heroes[0])
        self.do("guest", "claim", hero=heroes[1])
        self.do("host", "begin")

    def since(self, seq: int, who: str = "host") -> list[dict]:
        return [b for b in self.beats[who] if b["seq"] > seq]

    def last_seq(self) -> int:
        return self.table.beats.last_seq()
