"""Kept clips (game/voice/kept.py): a line made once is never made again, and the act's fixed lines are made while
the voice worker has nothing else to do, so a new game plays its opening at once. Fake engines only."""

import threading
import time

from game.voice import audio
from game.voice.kept import Kept, fixed_lines, key_of
from game.voice.speaker import Speaker
from tests.table.real_world import real_content

VOICES = {"narrator": {"kokoro": {"voice": "bm_george", "lang": "en-gb", "speed": 0.86}}}


class Counting:
    name = "fake"

    def __init__(self):
        self.calls = []
        self.gate = threading.Event()
        self.gate.set()

    def warm(self):
        return None

    def synth(self, text, mood, spec):
        self.gate.wait(5)
        self.calls.append(text)
        return audio.silence(0.2)


def test_the_key_names_everything_that_makes_the_sound():
    base = key_of("kokoro", {"voice": "bm_george"}, "", "Hello.")
    assert base == key_of("kokoro", {"voice": "bm_george"}, "", "Hello.")
    assert base != key_of("kokoro", {"voice": "bm_daniel"}, "", "Hello.")
    assert base != key_of("kokoro", {"voice": "bm_george"}, "low", "Hello.")
    assert base != key_of("kokoro", {"voice": "bm_george"}, "", "Hello!")


def test_a_line_made_once_is_played_from_the_kept_clip_in_a_new_game(tmp_path):
    first = Counting()
    one = Speaker(first, VOICES, tmp_path / "saves", kept=Kept(tmp_path / "kept"))
    rel = one.submit("g1", 3, "narrator", "Morning in Thimblewick.")
    assert one.wait(rel, 5)
    one.close(5)
    again = Counting()
    two = Speaker(again, VOICES, tmp_path / "saves", kept=Kept(tmp_path / "kept"))
    rel = two.submit("g2", 3, "narrator", "Morning in Thimblewick.")
    assert two.wait(rel, 5) and two.ms(rel) == 200
    two.close(5)
    assert first.calls == ["Morning in Thimblewick."] and again.calls == []


def test_fixed_lines_are_made_while_idle_and_never_ahead_of_a_line_of_the_game(tmp_path):
    engine = Counting()
    engine.gate.clear()
    voices = Speaker(engine, VOICES, tmp_path / "saves", kept=Kept(tmp_path / "kept"))
    rel = voices.submit("g1", 1, "narrator", "A line of the game.")
    voices.prepare([("narrator", "The prologue.", ""), ("narrator", "The opening.", "")])
    engine.gate.set()
    assert voices.wait(rel, 5)
    deadline = time.monotonic() + 5
    while len(engine.calls) < 3 and time.monotonic() < deadline:
        time.sleep(0.02)
    voices.close(10)
    assert engine.calls[0] == "A line of the game."
    assert sorted(engine.calls[1:]) == ["The opening.", "The prologue."]


def test_the_act_has_its_prologue_opening_and_cutscene_lines_as_fixed_lines():
    lines = fixed_lines(real_content())
    assert lines[0][0] == "narrator" and "sneezed" in lines[0][1]
    assert any(voice == "snikk" for voice, _, _ in lines)
    assert len(lines) >= 10
