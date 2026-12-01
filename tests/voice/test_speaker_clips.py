"""A long line voiced as sentence clips by the Speaker (game/voice/clips.py, docs/notes/voice.md): the clips in order,
the first ready soonest, at <seq>.wav, <seq>-1.wav...; kept clips of fixed lines kept clip by clip. Fake engines."""

import pytest

from game.voice.speaker import Speaker
from tests.voice.test_speaker import VOICES, Gated, Recorder  # noqa: F401 - the fixtures' engines


@pytest.fixture
def recorder():
    return Recorder()


@pytest.fixture
def make(tmp_path):
    made = []

    def build(engine, root=tmp_path):
        s = Speaker(engine, VOICES, root)
        made.append(s)
        return s

    yield build
    for s in made:
        s.close()


LONG = (
    "Folio flutters over the well rope, pages rustling thoughtfully. A guide, dear Roman? "
    "Alas, none in sight. Only this rope, this pie, and my excellent spine!"
)


def test_a_long_line_is_voiced_as_sentence_clips_in_order_the_first_ready_soonest(make, tmp_path):
    engine = Gated()
    s = make(engine)
    rels = s.submit_clips("g-1", 9, "narrator", LONG, "")
    assert rels == ["g-1/9.wav", "g-1/9-1.wav"]
    engine.gate.set()
    first = s.wait(rels[0], 5)
    assert first == (tmp_path / "g-1" / "audio" / "9.wav").read_bytes()
    assert s.wait(rels[1], 5) == (tmp_path / "g-1" / "audio" / "9-1.wav").read_bytes()
    assert [c[0] for c in engine.calls] == [
        "Folio flutters over the well rope, pages rustling thoughtfully.",
        "A guide, dear Roman? Alas, none in sight. Only this rope, this pie, and my excellent spine!",
    ]
    assert s.ms(rels[1]) == 1700  # 17 words


def test_a_short_line_is_one_clip_at_the_old_path(make, recorder):
    s = make(recorder)
    assert s.submit_clips("g", 3, "nib", "Unhand that crust!", "") == ["g/3.wav"]


def test_kept_clips_of_fixed_lines_are_made_and_used_clip_by_clip(tmp_path, recorder):
    from game.voice.kept import Kept

    kept = Kept(tmp_path / "kept")
    s = Speaker(recorder, VOICES, tmp_path / "saves", kept=kept)
    s.prepare([("narrator", LONG, "")])
    s.close()
    made = len(recorder.calls)
    assert made == 2  # one kept clip per sentence clip
    again = Speaker(recorder, VOICES, tmp_path / "saves", kept=kept)
    rels = again.submit_clips("g", 1, "narrator", LONG, "")
    assert all(again.wait(rel, 5) for rel in rels)
    again.close()
    assert len(recorder.calls) == made  # both clips came from the kept ones


@pytest.mark.parametrize("rel", ["g/1-x.wav", "g/1-.wav", "g/1-123.wav"])
def test_a_bad_clip_path_answers_none(make, recorder, rel):
    s = make(recorder)
    assert s.wait(rel, 0.01) is None


def test_with_clips_off_a_long_line_is_one_file(tmp_path, recorder):
    s = Speaker(recorder, VOICES, tmp_path, clips=False)
    assert s.submit_clips("g", 9, "narrator", LONG, "") == ["g/9.wav"]
    s.close()
