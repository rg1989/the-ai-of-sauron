"""Cut a round frame painted on flat magenta (Gemini, docs/spend.md "play screen frames") into a clear PNG: the
magenta inside and outside keyed out (tools/playthrough/cut_cursors.py keyed), trimmed to the ring and scaled to SIZE
px. The play screen wears it round the minimap and the hero's round card (web/css/hero-card.css). Needs Pillow (the
system python3 has it):

    python3 tools/cut_ring.py <painting.png> web/img/hud/ring.png
"""

import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent / "playthrough"))
from cut_cursors import keyed  # noqa: E402

SIZE = 512  # px: shown at about 240, so sharp on a dense screen


def cut(painting: str, out: str) -> None:
    ring = keyed(Image.open(painting).convert("RGB").resize((SIZE * 2, SIZE * 2), Image.LANCZOS))
    box = ring.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox()
    ring = ring.crop(box).convert("RGBa").resize((SIZE, SIZE), Image.LANCZOS).convert("RGBA")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    ring.save(out, optimize=True)


if __name__ == "__main__":
    cut(sys.argv[1], sys.argv[2])
