"""Speech to text for a seat (docs/SPEC.md section 9): the player may act, the zone's names are the hint, and any
failure of the engines is the same short refusal to the player.

    transcribe(table, player, seat, audio, ext) -> text      (called with no lock held; takes it for the check)
"""

import logging

from game.table import seats
from game.table.errors import NOT_NOW, Refused

log = logging.getLogger("game.table")

NOT_HEARD = "I could not make out any words. Try again, or type it."


def transcribe(table, player, seat: int, audio: bytes, ext: str) -> str:
    with table.lock:
        seats.may_act(table.game, table.clients, player.id, seat, table.clock())
        hint = ", ".join(f.name for f in table.game.figures.values() if f.zone == table.game.zone)
    try:
        return _hear(table, audio, ext, hint)
    except Exception as err:  # noqa: BLE001 - any failure of the engines is the same to the player
        log.warning("speech to text failed: %s", err)
        raise Refused(NOT_NOW, NOT_HEARD) from None


def _hear(table, audio: bytes, ext: str, hint: str) -> str:
    if table.hear is not None:
        return table.hear(audio, ext, hint)
    from game.voice import stt

    return stt.transcribe(audio, suffix=f".{ext}", hint=hint)[0]
