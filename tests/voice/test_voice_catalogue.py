"""Every voice of the catalogue (content/catalog/voices.json) has a Kokoro voice and an ElevenLabs voice of its own,
and the content check (game/content/check_voices_eleven.py) says so at load."""

import copy
from pathlib import Path

from game.content import check_voices_eleven
from game.content.library import load_all
from tests.table.real_world import real_content


def test_every_voice_of_the_catalogue_has_both_voices():
    voices = real_content().voices
    for key, voice in voices.items():
        assert "kokoro" in voice, key
        assert "elevenlabs" in voice, key


def test_the_real_catalogue_passes_the_elevenlabs_check():
    assert check_voices_eleven.problems(real_content()) == []


def test_no_two_speakers_heard_in_one_zone_share_an_elevenlabs_voice():
    """In every campaign. Speakers of two worlds never meet, so they may share a voice (the gothic cast borrows
    the first world's ElevenLabs voices until the owner casts it)."""
    contents, problems = load_all(Path(real_content().root))
    assert problems == [] and len(contents) >= 2
    for campaign, content in contents.items():
        assert check_voices_eleven.shared_problems(content) == [], campaign


def _with(edit):
    content = copy.deepcopy(real_content())
    edit(content.voices)
    return check_voices_eleven.problems(content)


def test_a_voice_without_an_elevenlabs_voice_is_a_problem():
    found = _with(lambda voices: voices["nib"].pop("elevenlabs"))
    assert found == ["voice nib: no ElevenLabs voice (an 'elevenlabs' entry with its voice id)"]


def test_a_bad_id_or_speed_is_a_problem():
    found = _with(lambda voices: voices["nib"]["elevenlabs"].update(id="not an id", speed=3))
    assert "voice nib: ElevenLabs voice id 'not an id' is not 20 letters and digits" in found
    assert "voice nib: ElevenLabs speed 3 is not between 0.7 and 1.2" in found


def test_two_speakers_of_one_zone_with_one_elevenlabs_voice_is_a_problem():
    def share(voices):
        voices["gorp"]["elevenlabs"] = dict(voices["nib"]["elevenlabs"])

    found = _with(share)
    assert any("gorp" in line and "nib" in line and "share the ElevenLabs voice" in line for line in found)


def test_a_direction_is_a_few_plain_words():
    def bad(voices):
        voices["fizzwick"]["elevenlabs"]["direction"] = "[shout] " + "very " * 10

    assert any("direction" in problem for problem in _with(bad))
