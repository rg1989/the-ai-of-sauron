"""Refused: why a change to the board cannot be made, as a sentence the player or the DM can act on.

A subclass of the table's Refused (game/table/errors.py), so a command that calls the stagehand answers it as is:
409 (not now) unless the caller says otherwise. Rules calls answer a reason (a str) when they refuse; refuse_if
turns that into a Refused.
"""

from game.table import errors


class Refused(errors.Refused):
    def __init__(self, reason: str, status: int = errors.NOT_NOW):
        super().__init__(status, reason)


def refuse_if(found) -> None:
    """A rules call answered a reason (str): raise it."""
    if isinstance(found, str):
        raise Refused(found)
