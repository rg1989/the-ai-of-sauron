"""A long line voiced as sentence clips (docs/notes/voice.md): Kokoro makes speech at about 0.5x real time while the
Mac is busy, and a line was one file, so a long DM line waited for its whole synthesis before the first sound. The
Speaker voices the clips in order, so the first is ready soonest, and the screen plays them back to back.

    split(text) -> [clip, ...]   after . ! ? ... or … followed by a space (and not by a small letter: "noon... and"
                                 goes on); pieces join until a clip has MIN_CLIP characters or more; a tail shorter
                                 than TAIL joins the clip before it. " ".join(clips) is the text.
"""

import re

MIN_CLIP = 60
TAIL = 30
END = re.compile(r"(?<=[.!?…])\s+(?=[^\sa-z])")


def split(text: str) -> list[str]:
    text = " ".join((text or "").split())
    if not text:
        return []
    clips: list[str] = []
    current = ""
    for piece in END.split(text):
        current = f"{current} {piece}".strip()
        if len(current) >= MIN_CLIP:
            clips.append(current)
            current = ""
    if current and clips and len(current) < TAIL:
        clips[-1] = f"{clips[-1]} {current}"
    elif current:
        clips.append(current)
    return clips
