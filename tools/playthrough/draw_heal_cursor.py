"""Draw the heal cursor (a gold heart with a cream plus, outlined in dark brown, as the painted icons are) into
web/img/cursors/heal.png (32x32) and heal-48.png (48x48). Drawn in code: no paid generation (play-3 finding 16:
heal had a plain pointer). Needs Pillow (the system python3 has it; the project does not depend on it):

    python3 tools/playthrough/draw_heal_cursor.py web/img/cursors
"""

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

BIG = 512
OUTLINE = (52, 20, 4, 255)
GOLD = (222, 172, 78, 255)
LIGHT = (244, 204, 112, 255)
CREAM = (255, 246, 220, 255)


def heart(scale: float, dx: float = 0, dy: float = 0) -> list[tuple[float, float]]:
    points = []
    for step in range(360):
        t = math.radians(step)
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        points.append((BIG / 2 + dx + x * scale, BIG / 2 + dy + 18 + y * scale))
    return points


def plus(draw: ImageDraw.ImageDraw, size: float, width: float, fill, dy: float = -10) -> None:
    cx, cy = BIG / 2, BIG / 2 + dy
    draw.rounded_rectangle((cx - width, cy - size, cx + width, cy + size), radius=width * 0.5, fill=fill)
    draw.rounded_rectangle((cx - size, cy - width, cx + size, cy + width), radius=width * 0.5, fill=fill)


def paint() -> Image.Image:
    image = Image.new("RGBA", (BIG, BIG), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.polygon(heart(14.5), fill=OUTLINE)
    draw.polygon(heart(12.6), fill=GOLD)
    draw.polygon(heart(7.5, -40, -40), fill=LIGHT)
    plus(draw, 92, 34, OUTLINE)
    plus(draw, 78, 21, CREAM)
    return image.filter(ImageFilter.SMOOTH)


def main(out: Path) -> None:
    image = paint()
    for suffix, size in (("", 32), ("-48", 48)):
        image.resize((size, size), Image.LANCZOS).save(out / f"heal{suffix}.png")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
