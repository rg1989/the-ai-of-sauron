"""A tiny, valid content tree and art folder in tmp_path, for the loader and checker tests.

Two zones (`meadow` with the start, `cave` down a hole), one unbuilt zone (`forest`), a companion that follows the
party, a kobold holding a pie, one ready hero with its portrait, a cover for the story card. Tests change one thing
with `edit()` and look for one problem.
"""

import json
import struct
import zipfile
from pathlib import Path

import pytest

DATA = Path(__file__).with_name("tree.json")
ROWS_MEADOW = [
    "########",
    "#......#",
    "#......#",
    "#..>...#",
    "#......#",
    "########",
]
ROWS_CAVE = [
    "CCCCCC",
    "Cc>ccC",
    "CccccC",
    "CCCCCC",
]


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1))


def edit(path: Path, change) -> None:
    """Read a JSON file, let `change(data)` change it in place, write it back."""
    data = json.loads(path.read_text())
    change(data)
    write_json(path, data)


def write_glb(path: Path, nodes=(), animations=()) -> None:
    """A GLB whose JSON chunk names these nodes and animations (no meshes: the checker reads the JSON only)."""
    doc = {
        "asset": {"version": "2.0"},
        "nodes": [{"name": n} for n in nodes],
        "animations": [{"name": a, "channels": [], "samplers": []} for a in animations],
    }
    chunk = json.dumps(doc).encode()
    chunk += b" " * (-len(chunk) % 4)
    body = struct.pack("<II", len(chunk), 0x4E4F534A) + chunk
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(struct.pack("<III", 0x46546C67, 2, 12 + len(body)) + body)


def write_jpg(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\xff\xd8\xff")


def write_voices(path: Path, ids) -> None:
    """A Kokoro voices file: an npz (zip) archive with one <id>.npy member per voice."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        for voice in ids:
            archive.writestr(f"{voice}.npy", b"")


def _zone(zone_id: str, rows: list[str], legend: dict, exits: dict, spawns: list) -> dict:
    return {
        "id": zone_id,
        "name": zone_id.title(),
        "place": "village",
        "width": len(rows[0]),
        "height": len(rows),
        "light": 6,
        "tint": "morning",
        "rows": rows,
        "legend": legend,
        "spawns": {"hero": spawns},
        "exits": exits,
        "objects": {"F2": {"name": "The old stump", "uses": ["Sit on it"]}},
        "diorama": {"models": [{"set": "stump", "at": [5.5, 1.5]}]},
    }


def _data() -> dict:
    """The act, the catalogues and the hero of the tree (tests/content/tree.json), fresh for each tree."""
    return json.loads(DATA.read_text())


def build(tmp_path: Path) -> tuple[Path, Path]:
    """Write the content tree (returned first) and the art root that holds art/ and data/ (second)."""
    content, art = tmp_path / "content", tmp_path / "repo"
    world = content / "worlds" / "test-world"
    write_json(
        world / "world.json",
        {
            "id": "test-world",
            "name": "Test World",
            "acts": ["test-act"],
            "narrator": {"voice": "narrator"},
            "credits": {},
        },
    )
    data = _data()
    write_json(world / "acts" / "test-act.json", data["act"])
    meadow_exits = {
        "D4": {"to": "The cave (down the hole)", "zone": "cave", "arrive": "C2"},
        "H3": {"to": "The forest", "zone": "forest", "closed": "The forest is a chapter still to come."},
    }
    write_json(
        world / "zones" / "meadow.json",
        _zone("meadow", ROWS_MEADOW, {".": "grass", "#": "wall", ">": "stairs"}, meadow_exits, [[1, 3], [2, 3]]),
    )
    cave_exits = {"C2": {"to": "The meadow (up the hole)", "zone": "meadow", "arrive": "D4"}}
    cave = _zone("cave", ROWS_CAVE, {"c": "cave-floor", "C": "cave-wall", ">": "stairs"}, cave_exits, [[1, 2]])
    cave["objects"] = {"E3": {"name": "A glowing crystal", "uses": ["Tap it"]}}
    cave["diorama"] = {"models": []}
    write_json(world / "zones" / "cave.json", cave)
    for name, catalogue in data["catalog"].items():
        write_json(content / "catalog" / f"{name}.json", catalogue)
    write_json(content / "heroes" / "ann.json", data["hero"])
    write_json(
        content / "kit" / "sets" / "stump.json",
        {
            "id": "stump",
            "about": "An old tree stump.",
            "size": [0.8, 0.8],
            "blocks": True,
            "parts": [{"model": "nature/stump.glb", "at": [0, 0, 0]}],
        },
    )
    write_glb(art / "art" / "models" / "kobold.rigged.glb", ["Hip", "R_Hand"], ["idle", "walk"])
    write_glb(art / "art" / "models" / "book.glb")
    write_glb(art / "art" / "models" / "ann.glb")
    write_glb(art / "art" / "kit" / "models" / "nature" / "stump.glb")
    write_json(art / "art" / "kit" / "models" / "props" / "Pie.gltf", {"asset": {"version": "2.0"}})
    grounds = {zone: {"file": f"grounds/{zone}-r2.jpg"} for zone in ("meadow", "cave")}
    write_json(content / "kit" / "index.json", {"grounds": grounds})
    for zone in grounds:  # the board loads the painting the kit index names (LESSONS R7)
        write_jpg(art / "art" / "kit" / "grounds" / f"{zone}-r2.jpg")
    (art / "art" / "cutscenes").mkdir(parents=True, exist_ok=True)
    (art / "art" / "cutscenes" / "hello.jpg").write_bytes(b"\xff\xd8\xff")
    write_jpg(art / "art" / "portraits" / "runaway-bestiary" / "ann.jpg")  # the hero's portrait (check_cards.py)
    write_voices(
        art / "data" / "kokoro" / "voices-v1.0.bin", ["bm_george", "bm_fable", "bm_daniel", "af_jessica", "af_heart"]
    )
    return content, art


@pytest.fixture
def tree(tmp_path):
    """(content root, art root) of a fresh valid tree."""
    return build(tmp_path)
