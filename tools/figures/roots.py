"""Where the figure tool reads and writes. Every path hangs off four roots, so a test puts all of them in tmp_path.

Roots.default() -> the repository's content/, art/, docs/spend.md and recordings/ (game/config.py)
raw(world)                  art/kit/raw/<world>/            the paintings, Tripo's files, the state files
painting(world, id)         .../<id>.jpg
state(world, id)            .../<id>.state.json            the format of the lead's tripo_figure.py
part(world, id, part)       .../<id>.<part>.glb            part: model, rig, rigged
shrunk(world, id)           art/models/<world>/<id>.rigged.glb
entry_file(world, id)       "art/models/<world>/<id>.rigged.glb"   the catalogue's `file` (from the repo root)
casting(world)              content/worlds/<world>/casting.json
catalog()                   content/catalog/figures.json
sheet(world)                recordings/figures/<world>/sheet.html
"""

import os
from dataclasses import dataclass
from pathlib import Path

from game.config import Config


@dataclass(frozen=True)
class Roots:
    content: Path
    art: Path
    spend: Path
    recordings: Path

    @classmethod
    def default(cls) -> "Roots":
        config = Config.from_env()
        root = Path(config.root)
        return cls(Path(config.content), Path(config.art), root / "docs" / "spend.md", root / "recordings")

    def raw(self, world: str) -> Path:
        return self.art / "kit" / "raw" / world

    def painting(self, world: str, fid: str) -> Path:
        return self.raw(world) / f"{fid}.jpg"

    def state(self, world: str, fid: str) -> Path:
        return self.raw(world) / f"{fid}.state.json"

    def part(self, world: str, fid: str, part: str) -> Path:
        return self.raw(world) / f"{fid}.{part}.glb"

    def shrunk(self, world: str, fid: str) -> Path:
        return self.art / "models" / world / f"{fid}.rigged.glb"

    def entry_file(self, world: str, fid: str) -> str:
        return "/".join(("art", "models", world, f"{fid}.rigged.glb"))

    def casting(self, world: str) -> Path:
        return self.content / "worlds" / world / "casting.json"

    def catalog(self) -> Path:
        return self.content / "catalog" / "figures.json"

    def sheet(self, world: str) -> Path:
        return self.recordings / "figures" / world / "sheet.html"


def relative(path: Path, start: Path) -> str:
    """`path` as a link from a page in `start` (forward slashes)."""
    return os.path.relpath(path, start).replace(os.sep, "/")
