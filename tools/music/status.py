"""Where a track of the sheet stands, read from the files. Free.

status(roots, track, tries) -> Status(word, path, note)
  word: "adopted" | "to adopt" | "made" | "to make" | "failed" | "wrong" (an archive source that is not there)
library_folders(roots) -> {folder: [file name]}     the folders that hold a track today (the server's listing)
"""

from dataclasses import dataclass
from pathlib import Path

from game.server.music_library import library
from tools.music import archive, sheet_file
from tools.music.sheet_file import MusicError


@dataclass(frozen=True)
class Status:
    word: str
    path: Path | None
    note: str = ""

    @property
    def paid(self) -> bool:
        return self.word in ("to make", "failed")


def status(roots, track, tries: dict) -> Status:
    if track.source:
        try:
            path = archive.adopted_file(roots, track)
        except MusicError as wrong:
            return Status("wrong", None, str(wrong))
        return Status("adopted" if path.is_file() else "to adopt", path)
    path = sheet_file.made_file(roots, track)
    if path.is_file():
        return Status("made", path)
    failed = (tries.get(track.id) or {}).get("failed")
    return Status("failed", path, failed) if failed else Status("to make", path)


def library_folders(roots) -> dict:
    return {folder: [url.rsplit("/", 1)[1] for url in urls] for folder, urls in library(str(roots.music)).items()}
