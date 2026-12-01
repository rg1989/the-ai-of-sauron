"""Cut the game menu's art (two Gemini paintings, docs/spend.md "menu art") into web/img/menu/.

The sheet is a 3 by 3 grid of emblems on flat magenta: an arrow in a wreath, a campfire, a moon over a tent; a
cogwheel, a key, a horn; an open door, a book, a die. The first seven are the game menu's entries (their ids:
web/js/ui/views.js gameMenuEntries); the book and the die are not used. Each is keyed out of the magenta, squared
and scaled to 128 px (tools/playthrough/cut_cursors.py does the same for the cursors): <entry>.png.

The frame is one painting on magenta, magenta inside it too: keyed, trimmed to the frame and scaled to FRAME_WIDTH,
saved as frame.webp. The game menu draws it as a border image (web/css/menus.css): after a new painting, look at
the slices there. Needs Pillow (the system python3 has it; the project does not depend on it):

    python3 tools/cut_menu_art.py recordings/menu-art/sheet-1.png recordings/menu-art/frame-1.png web/img/menu
"""

import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent / "playthrough"))
from cut_cursors import keyed, shrink, squared  # noqa: E402

ENTRIES = ["resume", "rest-short", "rest-long", "settings", "keys", "sound", "main"]
EMBLEM = 128  # px: shown at about 52, so sharp on a dense screen
FRAME_WIDTH = 1120  # px: twice the menu box's width


def no_pink(picture: Image.Image) -> Image.Image:
    """The magenta that spilled into the painting (a pink floor under the door's light) made warm: on gold and
    bronze the blue is never above the green, so the blue is held at the green."""
    r, g, b, a = picture.split()
    return Image.merge("RGBA", (r, g, ImageChops.darker(b, g), a))


def trimmed(picture: Image.Image) -> Image.Image:
    """Cut to the painting; a stray speck at the picture's edge (not quite magenta) does not count."""
    solid = picture.getchannel("A").point(lambda v: 255 if v > 24 else 0).filter(ImageFilter.MinFilter(9))
    return picture.crop(solid.getbbox())


def cut_sheet(sheet_path: str, out: Path) -> None:
    sheet = Image.open(sheet_path).convert("RGB")
    cw, ch = sheet.width / 3, sheet.height / 3
    for i, entry in enumerate(ENTRIES):
        x, y = (i % 3) * cw, (i // 3) * ch
        icon = squared(keyed(sheet.crop((round(x), round(y), round(x + cw), round(y + ch)))))
        shrink(no_pink(icon), EMBLEM).save(out / f"{entry}.png", optimize=True)
        print(entry, icon.size)


def cut_frame(frame_path: str, out: Path) -> None:
    frame = trimmed(no_pink(keyed(Image.open(frame_path))))
    height = round(frame.height * FRAME_WIDTH / frame.width)
    small = frame.convert("RGBa").resize((FRAME_WIDTH, height), Image.LANCZOS).convert("RGBA")
    small.save(out / "frame.webp", quality=90, method=6)
    print("frame", frame.size, "->", small.size)


if __name__ == "__main__":
    folder = Path(sys.argv[3])
    folder.mkdir(parents=True, exist_ok=True)
    cut_sheet(sys.argv[1], folder)
    cut_frame(sys.argv[2], folder)
