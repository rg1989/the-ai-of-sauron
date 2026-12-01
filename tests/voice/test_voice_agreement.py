"""The load check and the engine agree on which voices are good (SPEC rule 2: a missing voice is an error at load,
never a line that fails in play). Every spec game/content/check_voices.py passes, KokoroEngine voices; every spec it
voices that the check refuses is a content fault. Fake voices file and fake model; nothing loads the real model."""

import zipfile

import numpy as np
import pytest

from game.content.check_voices import kokoro_ids, voice_problems
from game.voice import kokoro

IDS = ("bm_fable", "bm_daniel", "af_heart", "am_adam", "jf_alpha", "zm_yunxi")
SPECS = [
    {"voice": "bm_fable", "lang": "en-gb", "speed": 0.93},
    {"voice": "am_adam", "lang": "en-us", "speed": 1.0},  # not graded into the table, still in the file
    {"voice": "jf_alpha", "lang": "en-us", "speed": 1.0},
    {"voice": "bm_fable+bm_daniel", "lang": "en-gb", "speed": 1.0},
    {"voice": "af_heart + zm_yunxi + am_adam", "lang": "en-us", "speed": 2.0},
    {"voice": "af_heart+", "lang": "en-us", "speed": "1.1"},
    {"voice": "nobody", "lang": "en-us", "speed": 1.0},
    {"voice": "bm_fable+nobody", "lang": "en-gb", "speed": 1.0},
    {"voice": "", "lang": "en-gb", "speed": 1.0},
]


class FakeModel:
    def __init__(self, ids):
        self.voices = {v: np.full((510, 1, 256), i, dtype=np.float32) for i, v in enumerate(ids)}

    def create(self, text, voice, speed=1.0, lang="en-us"):
        return np.zeros(2400, dtype=np.float32), 24000


@pytest.fixture
def voices_file(tmp_path):
    path = tmp_path / kokoro.VOICES_FILE
    with zipfile.ZipFile(path, "w") as archive:
        for voice_id in IDS:
            archive.writestr(f"{voice_id}.npy", b"")
    return path


def speaks(spec: dict, model: FakeModel) -> bool:
    engine = kokoro.KokoroEngine("m.onnx", "v.bin", loader=lambda m, v: model)
    try:
        engine.synth("Hello there.", "hushed", spec)
    except ValueError:
        return False
    return True


@pytest.mark.parametrize("spec", SPECS, ids=[s["voice"] or "empty" for s in SPECS])
def test_the_engine_voices_exactly_what_the_load_check_passes(voices_file, spec):
    known = kokoro_ids(voices_file)
    passes = voice_problems("x", spec, known) == []
    model = FakeModel([*known, "af_nicole", "am_onyx"])  # the hushed mood's prosody donors
    assert speaks(spec, model) == passes
