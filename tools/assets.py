"""The art and the music as one archive for a release, so that a fresh clone can play (README "Art and music").
art/ and music/ are not in git: `make assets` gets this archive from the latest release and unpacks it.

    uv run python -m tools.assets pack [--root DIR] [--out FILE]

pack: every file under <root>/art and <root>/music except SKIP, into <out> (default
recordings/assets/art-and-music.tar.gz; <root> defaults to this repository). Then the proof: the archive is unpacked
into an empty folder and the content check (game/content/library.py) must pass there, as it must on a fresh clone.
When it does not, the missing files are printed, the archive is removed and the exit code is 1.

The owner attaches the archive to a release (his word for each one):

    gh release create assets-<date> recordings/assets/art-and-music.tar.gz --title "Art and music, <date>"

ponytail: `make assets` takes the latest release, so the art is not tied to a commit. Name the release in the
Makefile when an old commit must keep its own art.
"""

import argparse
import sys
import tarfile
import tempfile
from collections.abc import Callable
from pathlib import Path

from game.config import REPO
from game.content.library import check_all, load_all

NAME = "art-and-music.tar.gz"
FOLDERS = ("art", "music")
KEEP = ("art/vendor/polypizza-quaternius-animals/",)  # the critters: the game reads them where they came
SKIP = (
    "art/vendor/",  # the packs as they came (1.3 GB): the game reads art/kit/, made from them
    "art/kit/raw/",  # unconverted and replaced files
    # The packs of a campaign that is not on main yet (see SKIP_FOLDERS)
    "art/kit/models/quaternius-scifi-essentials-kit/",
    "art/kit/models/quaternius-modular-scifi-megakit/",
    "art/kit/models/sigilsvault-modular-cathedral-kit/",
)
# A campaign that is not on main yet: its people's models, faces, portraits and paintings, in any folder of these
# names. Its branch takes this out when it merges: the proof below names every file a campaign needs and lacks.
SKIP_FOLDERS = ("hive-karrow", "the-missing-tithe")
SKIP_NAMES = (".old", ".DS_Store")  # an old take of a picture (nina.old1.jpg), Finder's files

Check = Callable[[Path], list[str]]


def wanted(name: str) -> bool:
    """Whether the file at this path (from the root, with forward slashes) goes into the archive."""
    *folders, file = name.split("/")
    if any(part in file for part in SKIP_NAMES) or any(folder in SKIP_FOLDERS for folder in folders):
        return False
    if name.startswith(KEEP):
        return True
    return not name.startswith(SKIP)


def chosen(root) -> list[str]:
    """The files to pack, as sorted paths from the root."""
    root = Path(root)
    names = []
    for folder in FOLDERS:
        for file in (root / folder).rglob("*"):
            name = file.relative_to(root).as_posix()
            if file.is_file() and wanted(name):
                names.append(name)
    return sorted(names)


def pack(root, out) -> int:
    """Write the archive; the number of files in it."""
    names = chosen(root)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(out, "w:gz", compresslevel=6) as tar:
        for name in names:
            tar.add(Path(root) / name, arcname=name)
    return len(names)


def unpacked_problems(archive, check: Check) -> list[str]:
    """What `check` finds in the archive unpacked into an empty folder: what a fresh clone has after `make assets`."""
    with tempfile.TemporaryDirectory() as folder:
        with tarfile.open(archive) as tar:
            tar.extractall(folder, filter="data")
        return check(Path(folder))


def content_check(repo, voices_file) -> Check:
    """The content check of this repository's campaigns against a folder that holds art/ and music/. The folder
    gets the repository's web/ beside them, as a clone has it: the check reads the item icons there."""

    def check(folder: Path) -> list[str]:
        (folder / "web").symlink_to(Path(repo) / "web", target_is_directory=True)
        contents, problems = load_all(Path(repo) / "content")
        return problems + check_all(contents, folder, voices_file=voices_file)

    return check


def main(argv=None, out=None, check: Check | None = None) -> int:
    out = out or sys.stdout
    args = _parser().parse_args(argv)
    root = Path(args.root)
    if not (root / "art").is_dir():
        print(f"{root} has no art/ folder: name the folder that holds art/ and music/ with --root.", file=out)
        return 1
    archive = Path(args.out)
    count = pack(root, archive)
    megabytes = archive.stat().st_size / 1_000_000
    print(f"Packed {count} files, {megabytes:.0f} MB. Now the proof: unpack it and check the content.", file=out)
    check = check or content_check(REPO, root / "data" / "kokoro" / "voices-v1.0.bin")
    problems = unpacked_problems(archive, check)
    if problems:
        archive.unlink()
        print(f"A fresh clone cannot start with this archive ({len(problems)} problems). It is removed.", file=out)
        print("\n".join(f"- {problem}" for problem in problems), file=out)
        return 1
    print(f"A fresh clone can start with it: {archive}", file=out)
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m tools.assets", description="The art and the music, packed.")
    parser.add_argument("command", choices=("pack",))
    parser.add_argument("--root", default=REPO, help="the folder that holds art/ and music/ (default: this one)")
    parser.add_argument("--out", default=str(Path(REPO) / "recordings" / "assets" / NAME), help="the archive")
    return parser


if __name__ == "__main__":
    sys.exit(main())
