"""Draw the targeting cursors of a chosen entry (docs/action-panel.md section 5.1) into web/img/cursors/: `cast` (a
spell: a bold gold ring with four rune ticks and a bright spark at the hotspot, "a spell target selector"), `aim` (a
weapon attack or a common move: a bold crosshair, steel bars over a gold ring), and each one dim (`cast-dim`,
`aim-dim`: over bare ground, where a click uses nothing: the same picture at 60% opacity, its colours and its dark
outline kept, so it never fades into the dark board), as <name>.png (32x32, the cursor) and <name>-48.png (48x48,
the hover label's icon). In the weight of the painted cursors (attack, talk, heal): broad shapes, a thick dark
brown outline round the whole picture, a cream light on the gold. The middle of each picture is the hotspot. Drawn
in code: no paid generation. Needs Pillow (the system python3 has it; the project does not depend on it):

    python3 tools/playthrough/draw_target_cursors.py web/img/cursors
"""

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

BIG = 512
MID = BIG / 2
EDGE = 26  # the dark outline, in pixels of the big picture (about 1.6 px at 32)
OUTLINE = (52, 20, 4, 255)
GOLD = (226, 168, 62, 255)
DEEP = (178, 112, 30, 255)
LIGHT = (255, 230, 150, 255)
CREAM = (255, 250, 232, 255)
STEEL = (214, 222, 232, 255)
STEEL_DARK = (128, 140, 156, 255)
DIM_ALPHA = 0.6
SIZES = (("", 32), ("-48", 48))


def at(angle: float, radius: float) -> tuple[float, float]:
    turn = math.radians(angle)
    return MID + radius * math.cos(turn), MID + radius * math.sin(turn)


def ring(draw: ImageDraw.ImageDraw, radius: float, width: float, fill, grow: float = 0) -> None:
    outer = radius + width / 2 + grow
    draw.ellipse((MID - outer, MID - outer, MID + outer, MID + outer), outline=fill, width=int(width + 2 * grow))


def bar(draw: ImageDraw.ImageDraw, angle: float, near: float, far: float, width: float, fill, grow: float = 0):
    draw.line([at(angle, near - grow), at(angle, far + grow)], fill=fill, width=int(width + 2 * grow))


def dot(draw: ImageDraw.ImageDraw, radius: float, fill, grow: float = 0) -> None:
    r = radius + grow
    draw.ellipse((MID - r, MID - r, MID + r, MID + r), fill=fill)


def spark(draw: ImageDraw.ImageDraw, long: float, waist: float, fill, grow: float = 0) -> None:
    """A four-pointed star in the middle: the hotspot."""
    points = []
    for corner in range(8):
        radius = (long if corner % 2 == 0 else waist) + grow
        points.append(at(corner * 45 - 90, radius))
    draw.polygon(points, fill=fill)


def cast() -> Image.Image:
    image = Image.new("RGBA", (BIG, BIG), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    ticks = (45, 135, 225, 315)
    # The outline: everything a size bigger, in dark brown, under the colours.
    ring(draw, 138, 52, OUTLINE, EDGE)
    for angle in ticks:
        bar(draw, angle, 150, 210, 40, OUTLINE, EDGE)
    spark(draw, 70, 17, OUTLINE, EDGE * 0.6)
    # The gold ring, deep at its outer edge, lit at its inner edge; the rune ticks stand out of it.
    ring(draw, 138, 52, GOLD)
    ring(draw, 158, 12, DEEP)
    ring(draw, 120, 12, LIGHT)
    for angle in ticks:
        bar(draw, angle, 150, 210, 40, LIGHT)
        bar(draw, angle, 168, 200, 12, CREAM)
    spark(draw, 70, 17, CREAM)
    return image.filter(ImageFilter.SMOOTH)


def aim() -> Image.Image:
    image = Image.new("RGBA", (BIG, BIG), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    bars = (0, 90, 180, 270)
    ring(draw, 140, 50, OUTLINE, EDGE)
    for angle in bars:
        bar(draw, angle, 92, 216, 46, OUTLINE, EDGE)
    dot(draw, 18, OUTLINE, EDGE * 0.6)
    ring(draw, 140, 50, GOLD)
    ring(draw, 159, 12, DEEP)
    ring(draw, 122, 12, LIGHT)
    for angle in bars:
        bar(draw, angle, 92, 216, 46, STEEL)
        bar(draw, angle, 92, 216, 8, STEEL_DARK)  # the fuller down the middle of the steel
    dot(draw, 18, LIGHT)
    return image.filter(ImageFilter.SMOOTH)


def dim(image: Image.Image) -> Image.Image:
    """The same picture, its colours and outline kept, at 60% opacity."""
    faded = image.copy()
    faded.putalpha(image.getchannel("A").point(lambda value: int(value * DIM_ALPHA)))
    return faded


def main(out: Path) -> None:
    pictures = {"cast": cast(), "aim": aim()}
    pictures.update({f"{name}-dim": dim(image) for name, image in list(pictures.items())})
    for name, image in pictures.items():
        for suffix, size in SIZES:
            image.resize((size, size), Image.LANCZOS).save(out / f"{name}{suffix}.png")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
