"""The old game's music, archived (archive/old-project/music/: music/<place>/<mood>/<file>.mp3 and index.json, each
track with the place, the mood and the prompt it was made from). Read only: the archive is never changed.

    source_file(roots, track) -> Path      the archive's file a track takes `from`: "<place>/<mood>" when that
                                           folder holds one track, else "<place>/<mood>/<file name without .mp3>"
    adopted_file(roots, track) -> Path     where it goes: music/<the track's folder>/<the archive's file name>
    recorded_prompt(roots, path) -> str    the words the archive's index says it was made from ("" if none)
"""

import json
from pathlib import Path

from tools.music.sheet_file import MusicError, Track


def source_file(roots, track: Track) -> Path:
    named = roots.archive / track.source
    file = named.with_name(named.name + ".mp3")
    if file.is_file():
        return file
    tracks = sorted(named.glob("*.mp3")) if named.is_dir() else []
    if len(tracks) == 1:
        return tracks[0]
    if tracks:
        names = ", ".join(path.stem for path in tracks)
        raise MusicError(f"{track.id}: the archive's {track.source} holds {len(tracks)} tracks: name one ({names})")
    raise MusicError(f"{track.id}: the archive has no track at {track.source} ({roots.archive})")


def adopted_file(roots, track: Track) -> Path:
    return roots.music / track.folder / source_file(roots, track).name


def recorded_prompt(roots, path: Path) -> str:
    index = roots.archive / "index.json"
    if not index.is_file():
        return ""
    rel = path.relative_to(roots.archive).as_posix()
    entry = next((e for e in json.loads(index.read_text()) if e.get("file") == rel), None)
    return (entry or {}).get("prompt", "")
