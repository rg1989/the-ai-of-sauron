"""Where the picture tool reads and writes, all from the figure tool's roots (tools/figures/roots.py), so a test puts
everything in tmp_path.

    scene(roots, act, card)          art/cutscenes/<act>/<card>.jpg      a cover, a cutscene or an interlude card
    ground_now(roots, zone) -> path | None   the ground painting there is: the kit index's file, else <zone>.jpg
    ground_next(roots, zone)         where a new painting goes: art/kit/grounds/<zone>.jpg, or <zone>-r<n>.jpg when
                                     that is taken (a remote screen keeps an old painting by its name: LESSONS R13)
    painted(roots, pictures, card) -> path | None   the card's picture, when it is painted
    set_aside(path) -> path          an old scene card moved to <card>.old<n>.jpg beside it
    state(roots, world)              art/kit/raw/<world>/pictures.state.json: {card id: {tries, yes, failed?}}
    index(roots)                     content/kit/index.json
    page(roots, world)               recordings/pictures/<world>/sheet.html
    shown(roots, path) -> "art/..."  a path as the repository names it
"""

import json
from pathlib import Path

from tools.figures.roots import Roots


def scene(roots: Roots, act: str, cid: str) -> Path:
    return roots.art / "cutscenes" / act / f"{cid}.jpg"


def grounds(roots: Roots) -> Path:
    return roots.art / "kit" / "grounds"


def index(roots: Roots) -> Path:
    return roots.content / "kit" / "index.json"


def indexed_file(roots: Roots, zone: str) -> str | None:
    """The file the kit index names for the zone's ground ("grounds/<name>.jpg"), or None."""
    path = index(roots)
    if not path.is_file():
        return None
    return ((json.loads(path.read_text()).get("grounds") or {}).get(zone) or {}).get("file")


def ground_now(roots: Roots, zone: str) -> Path | None:
    named = indexed_file(roots, zone)
    if named and (roots.art / "kit" / named).is_file():
        return roots.art / "kit" / named
    plain = grounds(roots) / f"{zone}.jpg"
    return plain if plain.is_file() else None


def ground_next(roots: Roots, zone: str) -> Path:
    plain = grounds(roots) / f"{zone}.jpg"
    if not plain.exists():
        return plain
    n = 2
    while (grounds(roots) / f"{zone}-r{n}.jpg").exists():
        n += 1
    return grounds(roots) / f"{zone}-r{n}.jpg"


def painted(roots: Roots, pictures, card) -> Path | None:
    if card.kind == "ground":
        return ground_now(roots, card.zone)
    path = scene(roots, pictures.act, card.id)
    return path if path.is_file() else None


def set_aside(path: Path) -> Path:
    n = 1
    while (old := path.with_name(f"{path.stem}.old{n}{path.suffix}")).exists():
        n += 1
    path.rename(old)
    return old


def state(roots: Roots, world: str) -> Path:
    return roots.raw(world) / "pictures.state.json"


def page(roots: Roots, world: str) -> Path:
    return roots.recordings / "pictures" / world / "sheet.html"


def shown(roots: Roots, path: Path) -> str:
    try:
        return path.relative_to(roots.art.parent).as_posix()
    except ValueError:
        return str(path)
