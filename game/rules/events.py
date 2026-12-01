"""The events of one rules call (an attack, a catch, a creature's turn), told the moment each change is made.

A call that changes the board in several steps (a hit, then each drop, then the catch) records its events in
order and hands each one to the caller's hook (`on_event`) right after that change is made. The caller can then take
the snapshot of the board at that moment, so every beat shows the board as it was then: a caught creature still
stands beside its dropped pies for the hit and the drops, and leaves at its catch.
"""


class Events:
    """The events of one call, in order. Calling it with an event records the event and tells the hook."""

    def __init__(self, on_event=None):
        self.list: list[tuple] = []
        self.on_event = on_event

    def __call__(self, event: tuple) -> None:
        self.list.append(event)
        if self.on_event is not None:
            self.on_event(event)
