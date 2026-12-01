"""`face <world> <id...>`: the head and shoulders cut out of the figure's own painting (art/kit/raw/<world>/<id>.jpg)
into art/faces/<world>/<id>.jpg, 256 px square, where the turn strip asks for it (web/js/ui/initiative.js faceOf).
The default box is the head at the top middle of every painting; the casting sheet's `"face": [x, y, w, h]` (in
fractions of the painting) is a figure's own. A variant uses its model's painting and box. Free: ffmpeg cuts a
made-up picture in tmp_path here; nothing is written into art/."""

import json
import shutil
import subprocess

import pytest

from tools.figures import face
from tools.figures.cli import main
from tools.figures.deps import Deps
from tools.pictures.image_size import size_of

W, H = 160, 200  # the made-up painting, in the paintings' proportions (1792 by 2400 is 0.747; this is 0.8)
RED, BLUE, GREEN = (220, 30, 30), (40, 60, 200), (30, 200, 60)

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is not installed")


def made_up(path, head_box, colour=RED):
    """A blue picture with a coloured block where the head is (x, y, w, h in pixels), as a JPEG."""
    x0, y0, bw, bh = head_box
    pixels = bytearray()
    for y in range(H):
        for x in range(W):
            inside = x0 <= x < x0 + bw and y0 <= y < y0 + bh
            pixels += bytes(colour if inside else BLUE)
    path.parent.mkdir(parents=True, exist_ok=True)
    ppm = path.with_suffix(".ppm")
    ppm.write_bytes(f"P6 {W} {H} 255\n".encode() + bytes(pixels))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(ppm), str(path)], check=True)
    ppm.unlink()


def centre_colour(path):
    """The colour at the middle of a picture (ffmpeg turns it into raw RGB)."""
    raw = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True,
        check=True,
    ).stdout
    side = face.SIDE
    at = ((side // 2) * side + side // 2) * 3
    return tuple(raw[at : at + 3])


def near(colour, wanted):
    return all(abs(a - b) < 60 for a, b in zip(colour, wanted, strict=True))


def run(roots, *argv):
    said = []
    deps = Deps(roots=roots, web=None, env={}, say=said.append)
    return main(list(argv), deps), said


def with_sheet(roots, change):
    path = roots.casting("vale")
    sheet = json.loads(path.read_text())
    change(sheet)
    path.write_text(json.dumps(sheet))


def default_head():
    """The default box in pixels of the made-up painting, shrunk a little so the block lies inside it."""
    x, y, w, h = face.DEFAULT
    return (round((x + w / 4) * W), round((y + h / 4) * H), round(w / 2 * W), round(h / 2 * H))


@needs_ffmpeg
def test_the_default_box_cuts_the_head_at_the_top_middle(roots):
    made_up(roots.painting("vale", "lord"), default_head())
    code, said = run(roots, "face", "vale", "lord")
    out = roots.art / "faces" / "vale" / "lord.jpg"
    assert code == 0 and out.is_file()
    assert size_of(out.read_bytes()) == (face.SIDE, face.SIDE)
    assert near(centre_colour(out), RED)
    assert any("lord" in line and "faces/vale/lord.jpg" in line for line in said)


@needs_ffmpeg
def test_the_casting_sheet_gives_a_figure_its_own_box(roots):
    box = [0.0, 0.5, 0.4, 0.32]  # a wolf seen from the side: its head low at the left
    with_sheet(roots, lambda sheet: sheet["figures"]["wolf"].update(face=box))
    made_up(roots.painting("vale", "wolf"), (8, 110, 48, 48), GREEN)
    code, _ = run(roots, "face", "vale", "wolf")
    assert code == 0
    assert near(centre_colour(roots.art / "faces" / "vale" / "wolf.jpg"), GREEN)


@needs_ffmpeg
def test_a_variant_uses_its_model_s_painting_and_box(roots):
    with_sheet(roots, lambda sheet: sheet.update(variants={"pack-leader": {"of": "wolf", "name": "the leader"}}))
    made_up(roots.painting("vale", "wolf"), default_head(), GREEN)
    code, _ = run(roots, "face", "vale", "pack-leader")
    assert code == 0
    assert near(centre_colour(roots.art / "faces" / "vale" / "pack-leader.jpg"), GREEN)


def test_a_missing_painting_stops_that_figure_and_the_others_go_on(roots):
    code, said = run(roots, "face", "vale", "ilona")
    assert code == 1
    assert any("ilona" in line and "no painting" in line for line in said)


def test_a_bad_box_is_refused_with_the_reason(roots):
    with_sheet(roots, lambda sheet: sheet["figures"]["wolf"].update(face=[0.8, 0.1, 0.4, 0.2]))
    code, said = run(roots, "face", "vale", "wolf")
    assert code == 2
    assert said == [
        "wolf: face is [x, y, w, h] in fractions of the painting, each box inside it, not [0.8, 0.1, 0.4, 0.2]."
    ]


def test_an_unknown_figure_is_refused(roots):
    code, said = run(roots, "face", "vale", "nobody")
    assert code == 2 and "has no nobody" in said[0]


def test_the_square_stays_inside_the_painting():
    assert face.square((0.0, 0.0, 0.5, 0.2), 100, 200) == (0, 0, 50)  # the larger side, kept in the picture
    assert face.square((0.9, 0.95, 0.2, 0.1), 100, 200) == (80, 180, 20)
    assert face.square(face.DEFAULT, 1792, 2400) == (616, 72, 560)
