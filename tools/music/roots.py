"""Where the music tool reads and writes. Every path hangs off six roots, so a test puts all of them in tmp_path.

Roots.default() -> the repository's content/, music/, the old game's archive (archive/old-project/music/ here or
                   in a folder above: a worktree of this repository reads the main checkout's), docs/spend.md,
                   docs/CREDITS.md and recordings/ (game/config.py)
sheet(world)       content/worlds/<world>/music.json
zones(world)       content/worlds/<world>/zones/          acts(world)   .../acts/
tries(world)       music/<world>.tries.json               each track's tries (a file at the library's top is no
                                                           track: GET /music/library.json lists only folders)
page(world)        recordings/music/<world>/sheet.html
shown(path)        a path as the tool prints it: from the folder above music/ (or the content's) when inside
"""

import os
from dataclasses import dataclass
from pathlib import Path

from game.config import Config

ARCHIVE = Path("archive") / "old-project" / "music"


def find_archive(root: Path) -> Path:
    for folder in (root, *root.parents):
        if (folder / ARCHIVE).is_dir():
            return folder / ARCHIVE
    return root / ARCHIVE


@dataclass(frozen=True)
class Roots:
    content: Path
    music: Path
    archive: Path
    spend: Path
    credits: Path
    recordings: Path

    @classmethod
    def default(cls) -> "Roots":
        config = Config.from_env()
        root = Path(config.root)
        docs = root / "docs"
        return cls(
            Path(config.content),
            Path(config.music),
            find_archive(root),
            docs / "spend.md",
            docs / "CREDITS.md",
            root / "recordings",
        )

    def sheet(self, world: str) -> Path:
        return self.content / "worlds" / world / "music.json"

    def zones(self, world: str) -> Path:
        return self.content / "worlds" / world / "zones"

    def acts(self, world: str) -> Path:
        return self.content / "worlds" / world / "acts"

    def tries(self, world: str) -> Path:
        return self.music / f"{world}.tries.json"

    def page(self, world: str) -> Path:
        return self.recordings / "music" / world / "sheet.html"

    def shown(self, path: Path) -> str:
        for base in (self.music.parent, self.content.parent):
            try:
                return Path(path).relative_to(base).as_posix()
            except ValueError:
                continue
        return str(path)


def relative(path: Path, start: Path) -> str:
    """`path` as a link from a page in `start` (forward slashes)."""
    return os.path.relpath(path, start).replace(os.sep, "/")
