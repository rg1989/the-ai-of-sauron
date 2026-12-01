"""A game menu emblem with no paid painting (owner, 2026-11-22: Save and Load joined the game menu): the wreath of
an emblem already cut (web/img/menu/resume.png, its arrow taken out) round a game-icons.net glyph (web/icons/gi/,
CC BY 3.0, docs/CREDITS.md), painted in the arrow's bronze. Needs Pillow (the system python3 has it) and rsvg-convert:

    python3 tools/menu_emblem.py web/icons/gi/scroll-quill.svg web/img/menu/save.png
"""

import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[1]
WREATH = ROOT / "web/img/menu/resume.png"
SIZE = 128
HOLE = 34  # px: the radius taken out of the wreath's middle (the arrow)
GLYPH = 60  # px: the glyph's width and height
DARK, LIGHT = (92, 52, 22), (238, 178, 96)  # the arrow's bronze, shadow to light


def wreath() -> Image.Image:
    image = Image.open(WREATH).convert("RGBA")
    mask = Image.new("L", image.size, 255)
    middle = SIZE // 2
    ImageDraw.Draw(mask).ellipse((middle - HOLE, middle - HOLE, middle + HOLE, middle + HOLE), fill=0)
    image.putalpha(Image.composite(image.getchannel("A"), mask, mask))
    return image


def glyph(svg: Path) -> Image.Image:
    with tempfile.TemporaryDirectory() as folder:
        png = Path(folder) / "glyph.png"
        subprocess.run(["rsvg-convert", "-w", str(GLYPH), "-h", str(GLYPH), "-o", str(png), str(svg)], check=True)
        shape = Image.open(png).convert("RGBA").getchannel("A")
    shade = ImageOps.colorize(Image.linear_gradient("L").resize((GLYPH, GLYPH)).rotate(180), LIGHT, DARK)
    painted = shade.convert("RGBA")
    painted.putalpha(shape)
    return painted


def emblem(svg: Path, out: Path) -> None:
    image = wreath()
    at = (SIZE - GLYPH) // 2
    image.alpha_composite(glyph(svg), (at, at))
    image.save(out)


if __name__ == "__main__":
    emblem(Path(sys.argv[1]), Path(sys.argv[2]))
