"""The music library, as the page asks for it (GET /music/library.json, game/server/files.py): every track of the
music folder in the old game's layout, music/<place>/<mood>/<file>.mp3, by its folder. The page chooses a zone's
track from it (web/js/play/music-choice.js trackFor); a zone names its place and mood folders in its `music`.

    LIBRARY_URL = "/music/library.json"
    library(music_root) -> {"<place>/<mood>": ["/music/<place>/<mood>/<file>.mp3", ...]}   by name; {} when the
                           folder is missing. Only the two-level folders count (the title theme is not a place).
"""

import os

LIBRARY_URL = "/music/library.json"


def _folders(path: str) -> list[os.DirEntry]:
    try:
        return sorted((entry for entry in os.scandir(path) if entry.is_dir()), key=lambda entry: entry.name)
    except OSError:
        return []


def _tracks(path: str) -> list[str]:
    try:
        names = [entry.name for entry in os.scandir(path) if entry.is_file()]
    except OSError:
        return []
    return sorted(name for name in names if name.lower().endswith(".mp3") and not name.startswith("."))


def library(music_root: str) -> dict[str, list[str]]:
    out = {}
    for place in _folders(music_root):
        for mood in _folders(place.path):
            tracks = _tracks(mood.path)
            if tracks:
                out[f"{place.name}/{mood.name}"] = [f"/music/{place.name}/{mood.name}/{name}" for name in tracks]
    return out
