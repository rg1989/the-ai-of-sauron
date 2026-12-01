"""A scripted brain for tests: every package's tests drive the DM with it, so no test calls a network."""

import copy

from game.dm.brain import BrainError


class FakeBrain:
    """reply() pops the next scripted reply dict (or raises it, when it is an exception) and records the call."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls: list[tuple[str, str]] = []
        self.rooms: list[int] = []  # the reply length each call asked for (0: the provider's own)

    def reply(self, system: str, user: str, room: int = 0) -> dict:
        self.calls.append((system, user))
        self.rooms.append(room)
        if not self.replies:
            raise BrainError("the fake brain has no more replies")
        reply = self.replies.pop(0)
        if isinstance(reply, BaseException):
            raise reply
        return copy.deepcopy(reply)
