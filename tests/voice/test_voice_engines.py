"""Picking the speech engine (game/voice/engines.py) and the silent engine for tests and VOICE=off."""

import pytest

from game.voice import engines, kokoro


def test_the_silent_engine_gives_a_quarter_second_per_line():
    silent = engines.SilentEngine()
    pcm = silent.synth("Anything at all, however long it is.", "frantic", {"voice": "bm_george"})
    assert len(pcm) == 24000 // 4 * 2
    assert not any(pcm)
    silent.warm()  # nothing to load


@pytest.mark.parametrize("name", ["off", "silent"])
def test_off_and_silent_pick_the_silent_engine(name, tmp_path):
    assert isinstance(engines.make_engine(name, tmp_path), engines.SilentEngine)


def test_kokoro_needs_its_two_files(tmp_path):
    with pytest.raises(FileNotFoundError, match="Kokoro model file missing"):
        engines.make_engine("kokoro", tmp_path)
    (tmp_path / kokoro.MODEL_FILE).write_bytes(b"x")
    (tmp_path / kokoro.VOICES_FILE).write_bytes(b"x")
    made = engines.make_engine("kokoro", tmp_path)
    assert isinstance(made, kokoro.KokoroEngine)
    assert made.model_path == tmp_path / kokoro.MODEL_FILE


def test_an_unknown_engine_name_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="unknown voice engine 'piper'"):
        engines.make_engine("piper", tmp_path)
