"""A world's music sheet, content/worlds/<world>/music.json:

    {"tone": "<the campaign's tone, said in every prompt>",
     "tracks": {"<id>": {"kind": "music" | "ambience", "place": "...", "mood": "...", "prompt": "...",
                         "from": "<archive place>/<archive mood>[/<file name without .mp3>]"}}}

A music track is filed at music/<place>/<mood>/; an ambience loop at music/ambience/<mood or id>/ (its place, if
given, is "ambience"): the folders the game asks for (game/content/check_music.py folder_of, the one rule). A track
made from words is music/<folder>/<id>.mp3; one taken `from` the old game's archive keeps the archive's file name
(tools/music/archive.py). A made track needs its prompt; an adopted one may have none (the archive's index keeps the
words it was made from). The words sent to Lyria are the old prompts' proven form around the track's prompt and the
sheet's tone (text_of).

    load(roots, world) -> Sheet         MusicError names what is wrong
    pick(sheet, ids) -> [Track]         every track when ids is empty
    text_of(sheet, track) -> str        made_file(roots, track) -> Path
"""

import json
from dataclasses import dataclass
from pathlib import Path

from game.content.check_music import AMBIENCE, folder_of

KINDS = ("music", AMBIENCE)
MUSIC_HEAD = "Instrumental background music for a tabletop fantasy RPG scene."
MUSIC_TAIL = "No vocals. Steady and loopable, sits under spoken narration."
AMBIENCE_HEAD = "An ambient soundscape for a tabletop fantasy RPG scene, no music at all."
AMBIENCE_TAIL = (
    "A soundscape only: no melody, no instruments, no voices, no rhythm. Steady and seamlessly loopable, sits quietly "
    "under spoken narration and music."
)


class MusicError(Exception):
    """A plain sentence: the sheet, a track or a command is wrong; nothing was sent."""


@dataclass(frozen=True)
class Track:
    id: str
    kind: str
    place: str
    mood: str
    prompt: str
    source: str  # the archive's "<place>/<mood>[/<file stem>]", "" for a track made from words

    @property
    def folder(self) -> str:
        return folder_of(self.id, {"kind": self.kind, "place": self.place, "mood": self.mood})


@dataclass(frozen=True)
class Sheet:
    world: str
    tone: str
    tracks: dict  # id -> Track, in the sheet's order


def load(roots, world: str) -> Sheet:
    path = roots.sheet(world)
    if not path.is_file():
        raise MusicError(f"{world} has no music sheet: write {roots.shown(path)} (tools/music/README.md).")
    try:
        data = json.loads(path.read_text())
    except ValueError as wrong:
        raise MusicError(f"{roots.shown(path)} is not JSON: {wrong}") from None
    tone = data.get("tone")
    if not isinstance(tone, str) or not tone.strip():
        raise MusicError(f"{roots.shown(path)}: its tone is missing (the campaign's tone, said in every prompt)")
    tracks = data.get("tracks")
    if not isinstance(tracks, dict) or not tracks:
        raise MusicError(f"{roots.shown(path)}: it lists no tracks")
    return Sheet(world, tone.strip(), {tid: _track(tid, entry) for tid, entry in tracks.items()})


def _track(tid: str, entry) -> Track:
    if not isinstance(entry, dict) or entry.get("kind") not in KINDS:
        raise MusicError(f"track {tid}: its kind is music or ambience")
    kind = entry["kind"]
    place = entry.get("place") or (AMBIENCE if kind == AMBIENCE else "")
    mood = entry.get("mood") or (tid if kind == AMBIENCE else "")
    source = entry.get("from") or ""
    if kind == AMBIENCE and place != AMBIENCE:
        raise MusicError(f"track {tid}: an ambience loop is filed under music/ambience/ (leave its place out)")
    for key, value in (("place", place), ("mood", mood)):
        if not isinstance(value, str) or not value or "/" in value or value.startswith("."):
            raise MusicError(f"track {tid}: its {key} is one folder name")
    if not isinstance(source, str) or ".." in source or source.startswith("/"):
        raise MusicError(f"track {tid}: its from is <archive place>/<mood>[/<file>] inside the archive")
    prompt = entry.get("prompt") or ""
    if not source and (not isinstance(prompt, str) or not prompt.strip()):
        raise MusicError(f"track {tid}: a track made from words needs its prompt")
    return Track(tid, kind, place, mood, prompt.strip(), source)


def pick(sheet: Sheet, ids: list[str]) -> list[Track]:
    unknown = [tid for tid in ids if tid not in sheet.tracks]
    if unknown:
        raise MusicError(f"{', '.join(unknown)}: not a track of the {sheet.world} music sheet")
    return [sheet.tracks[tid] for tid in ids] if ids else list(sheet.tracks.values())


def text_of(sheet: Sheet, track: Track) -> str:
    if track.kind == AMBIENCE:
        return f"{AMBIENCE_HEAD} {track.prompt} {sheet.tone} {AMBIENCE_TAIL}"
    return f"{MUSIC_HEAD} {track.prompt} {sheet.tone} {MUSIC_TAIL}"


def made_file(roots, track: Track) -> Path:
    return roots.music / track.folder / f"{track.id}.mp3"
