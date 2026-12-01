"""The check of an act's `patience` (docs/notes/patience-design.md section 4, game/dm/prompt_patience.py): how the
teller sounds at each mood of the DM's patience with a player who fools around, and accidents that fit its world for
a mishap. Every key is optional; the act may leave the setting out (the engine's words).

    {"amused": "<text>", "irritated": "<text>", "angry": "<text>", "fed_up": "<text>", "mishaps": ["<text>", ...]}

    problems(content) -> [problem]
"""

from game.content.model import Content

MOODS = ("amused", "irritated", "angry", "fed_up")
KEYS = (*MOODS, "mishaps")


def problems(content: Content) -> list[str]:
    act = content.act
    words = act.patience
    if words is None:
        return []
    if not isinstance(words, dict):
        return [f"act {act.id}: patience is an object ({', '.join(KEYS)}), not {words!r}"]
    found = []
    for key, value in words.items():
        found += _entry(act.id, key, value)
    return found


def _entry(act: str, key: str, value) -> list[str]:
    if key == "mishaps" and _texts(value):
        return []
    if key == "mishaps":
        return [f"act {act}: patience mishaps is a list of accidents that fit this world, each a text"]
    if key not in MOODS:
        return [f"act {act}: patience knows {', '.join(MOODS)} and mishaps, not {key!r}"]
    if not isinstance(value, str):
        return [f"act {act}: patience {key} is a text (how the teller sounds at that mood), not {value!r}"]
    if not value.strip():
        return [f"act {act}: patience {key} is empty: write how the teller sounds at that mood, or leave it out"]
    return []


def _texts(value) -> bool:
    return isinstance(value, list) and bool(value) and all(isinstance(t, str) and t.strip() for t in value)
