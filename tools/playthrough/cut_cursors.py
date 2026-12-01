"""Cut the action cursor sheet (one Gemini painting, docs/spend.md "icons") into web/img/cursors/.

The sheet is a 3 by 3 grid on flat magenta: sword, speech bubble, door; hand, magnifying glass, arch with an arrow;
footsteps, barred circle, (empty). Each icon is keyed out of the magenta (alpha from how magenta a pixel is, the
magenta taken back out of the edge pixels), trimmed to its shape, centred on a square with a small margin and
scaled down with premultiplied alpha: <action>.png (32x32, the cursor) and <action>-48.png (48x48, the label's
icon). Needs Pillow (the system python3 has it; the project does not depend on it):

    python3 tools/playthrough/cut_cursors.py recordings/sight/cursor-sheet-1.png web/img/cursors
"""

import sys
from pathlib import Path

from PIL import Image

ORDER = ["attack", "talk", "door", "pickup", "look", "go", "walk", "no"]
MARGIN = 0.05  # of the square, round the icon
SIZES = {"": 32, "-48": 48}


def keyed(cell: Image.Image) -> Image.Image:
    """The cell with the magenta made clear: alpha falls as a pixel turns magenta (red and blue high, green low)."""
    out = []
    for r, g, b in cell.convert("RGB").getdata():
        pink = max(0, min(r, b) - g)  # 255 on pure magenta, 0 on gold and brown
        a = 1.0 if pink <= 60 else 0.0 if pink >= 200 else 1 - (pink - 60) / 140
        if a <= 0:
            out.append((0, 0, 0, 0))
            continue
        unmix = [max(0, min(255, round((c - (1 - a) * m) / a))) for c, m in ((r, 255), (g, 0), (b, 255))]
        out.append((*unmix, round(a * 255)))
    img = Image.new("RGBA", cell.size)
    img.putdata(out)
    return img


def squared(icon: Image.Image) -> Image.Image:
    box = icon.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox()
    icon = icon.crop(box)
    side = round(max(icon.size) * (1 + 2 * MARGIN))
    square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    square.paste(icon, ((side - icon.width) // 2, (side - icon.height) // 2))
    return square


def shrink(icon: Image.Image, px: int) -> Image.Image:
    return icon.convert("RGBa").resize((px, px), Image.LANCZOS).convert("RGBA")


def main(sheet_path: str, out_dir: str) -> None:
    sheet = Image.open(sheet_path).convert("RGB")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cw, ch = sheet.width / 3, sheet.height / 3
    for i, action in enumerate(ORDER):
        x, y = (i % 3) * cw, (i // 3) * ch
        icon = squared(keyed(sheet.crop((round(x), round(y), round(x + cw), round(y + ch)))))
        for suffix, px in SIZES.items():
            shrink(icon, px).save(out / f"{action}{suffix}.png", optimize=True)
        print(action, icon.size)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
