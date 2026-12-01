"""A voice is made with no table lock held (SPEC section 2: nothing slow under the lock): while the voice worker is
busy with a line, commands and the director go on, and the line's audio answers once it is made."""

import threading
import time

from game.voice import audio
from game.voice.speaker import Speaker
from tests.table.tables import GUEST, HOST, close, make_table


class Slow:
    """Holds every line until the test lets it go."""

    def __init__(self):
        self.gate = threading.Event()
        self.started = threading.Event()

    def warm(self):
        return None

    def synth(self, text, mood, spec):
        self.started.set()
        self.gate.wait(10)
        return audio.silence(0.5)


def test_a_voice_being_made_never_holds_the_table(tmp_path):
    table = make_table(tmp_path)
    engine = Slow()
    table.speaker.close(5)
    table.speaker = Speaker(engine, table.content.voices, tmp_path / "saves")
    try:
        table.subscribe(HOST)
        table.command(HOST, "claim", {"hero": "roman"})
        table.command(HOST, "begin", {})  # the narrator's prologue goes to the voice worker
        assert engine.started.wait(10)
        began = time.monotonic()
        table.subscribe(GUEST)
        table.command(GUEST, "name", {"name": "Nina"})  # takes the table lock
        assert time.monotonic() - began < 1.0
        line = next(b for b in table.beats.recent_lines(40) if b.get("audio"))
        rel = line["audio"].removeprefix("/audio/")
        engine.gate.set()
        assert table.audio(rel, 10) is not None
        assert table.idle(30)
    finally:
        engine.gate.set()
        close(table)
