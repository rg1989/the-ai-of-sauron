"""`face <world> <id...>`: a figure's face for the turn strip, cut out of its own painting. Free (ffmpeg, no call).

The turn strip shows a figure that is no hero by its model's face, /art/faces/<model>.jpg (web/js/ui/initiative.js
faceOf), and the catalogue key of a world's figure is "<world>/<id>": so the face of art/kit/raw/<world>/<id>.jpg
goes to art/faces/<world>/<id>.jpg, SIDE px square like the first campaign's (art/faces/runaway-bestiary/). Every
painting of a casting sheet has the same framing (the whole figure seen from the front, centred, the head at the
top middle), so one box fits them: DEFAULT, measured on Dorka, the lord, Marta and the risen dead (1792 by 2400 px:
the head from about 3 to 18 percent of the height, centred). A figure the default does not fit (the wolf is
painted from the side) says its own `"face": [x, y, w, h]` in the casting sheet, in fractions of the painting. The
box is made square on its larger side, kept inside the painting. A variant (casting.json `variants`) has no
painting of its own: its face is cut from its model's painting, with its model's box.

    DEFAULT, SIDE
    run_face(deps, world, ids) -> exit code    0 all made, 1 a figure had no painting (the others went on)
    box_of(sheet, fid) -> (x, y, w, h)         CastingError for a box that is not four fractions inside the picture
    square(box, width, height) -> (x, y, side) in pixels
"""

import json
from pathlib import Path

from tools.figures.casting import CastingError
from tools.figures.stop import Stop
from tools.pictures.image_size import size_of

DEFAULT = (0.34375, 0.03, 0.3125, 0.2333)  # 560 px square on a 1792 by 2400 painting, its top 72 px down
SIDE = 256
QUALITY = "3"  # ffmpeg's JPEG scale: 2 best .. 31 worst


def run_face(deps, world: str, ids: list[str]) -> int:
    sheet = _sheet(deps.roots, world)
    jobs = [(fid, _source(sheet, world, fid), box_of(sheet, fid)) for fid in ids]
    code = 0
    for fid, source, box in jobs:
        try:
            out = _cut(deps, world, fid, source, box)
        except Stop as stop:
            deps.say(str(stop))
            code = 1
            continue
        deps.say(f"{fid}: {out}")
    return code


def _sheet(roots, world: str) -> dict:
    path = roots.casting(world)
    if not path.is_file():
        raise CastingError(f"{world} has no casting sheet: {path} is missing.")
    return json.loads(path.read_text())


def _source(sheet: dict, world: str, fid: str) -> str:
    """The figure whose painting it is: the figure itself, or a variant's model."""
    figures, variants = sheet.get("figures", {}), sheet.get("variants", {})
    if fid in figures:
        return fid
    if fid in variants and variants[fid].get("of") in figures:
        return variants[fid]["of"]
    known = ", ".join([*figures, *variants])
    raise CastingError(f"The casting sheet of {world} has no {fid} (it has {known}).")


def _row(sheet: dict, fid: str) -> dict:
    """The casting row of the figure, or of a variant's model."""
    figures = sheet.get("figures", {})
    model = (sheet.get("variants", {}).get(fid) or {}).get("of")
    return figures.get(fid) or figures.get(model) or {}


def box_of(sheet: dict, fid: str) -> tuple[float, float, float, float]:
    own = _row(sheet, fid).get("face")
    if own is None:
        return DEFAULT
    if not _fits(own):
        raise CastingError(f"{fid}: face is [x, y, w, h] in fractions of the painting, each box inside it, not {own}.")
    return tuple(float(n) for n in own)


def _fits(box) -> bool:
    if not isinstance(box, list) or len(box) != 4 or not all(isinstance(n, int | float) for n in box):
        return False
    x, y, w, h = box
    return min(x, y) >= 0 and w > 0 and h > 0 and x + w <= 1 and y + h <= 1


def square(box, width: int, height: int) -> tuple[int, int, int]:
    x, y, w, h = box
    side = min(max(round(w * width), round(h * height)), width, height)
    left = round((x + w / 2) * width - side / 2)
    top = round((y + h / 2) * height - side / 2)
    return min(max(left, 0), width - side), min(max(top, 0), height - side), side


def _cut(deps, world: str, fid: str, source: str, box) -> Path:
    painting = deps.roots.painting(world, source)
    if not painting.is_file():
        raise Stop(f"{fid}: no painting at {painting}: paint the figure first (paint {world} {source}).")
    left, top, side = square(box, *size_of(painting.read_bytes()))
    out = deps.roots.art / "faces" / world / f"{fid}.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    crop = f"crop={side}:{side}:{left}:{top},scale={SIDE}:{SIDE}"
    command = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(painting), "-vf", crop, "-q:v", QUALITY, str(out)]
    code, said = deps.runner(command)
    if code != 0:
        raise Stop(f"{fid}: ffmpeg could not cut the face: {said}")
    return out
