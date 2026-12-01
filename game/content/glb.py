"""What a 3D model file says about itself: its glTF JSON, its node (bone) names and the roles its clips play.

    model_json(path) -> dict        the JSON of a .glb (its first chunk) or a .gltf; ValueError when it is neither
    node_names(doc) -> set[str]     every node name (bones are nodes)
    roles(doc) -> set[str]          the roles its animations play: idle, walk, attack, hit, fall

The role names are the old board's (web/js/board3d/clips.js): Tripo's `slash` is the attack, `hurt` the hit, the
quadrupeds' `preset:quadruped:walk` the walk, the Sketchfab heroes' `Idle`, `Walk`, `Attack` themselves.
"""

import json
import re
import struct
from pathlib import Path

GLB_MAGIC = 0x46546C67  # "glTF"
JSON_CHUNK = 0x4E4F534A  # "JSON"

ROLES = {
    "idle": re.compile(r"idle|relax|wait|breath", re.I),
    "walk": re.compile(r"walk|march", re.I),
    "attack": re.compile(r"slash|punch|attack|\batk|swing|chop|strike|kick|shoot|cast|bite|claw", re.I),
    "hit": re.compile(r"hurt|hit|damage|flinch|recoil", re.I),
    "fall": re.compile(r"fall|death|die|dead|defeat|knock", re.I),
}
NOT_ROLE = {"walk": re.compile(r"jump|run", re.I), "attack": re.compile(r"block", re.I)}


def model_json(path) -> dict:
    """The glTF JSON of a model file. A .gltf is JSON; a .glb starts with the glTF magic and a JSON chunk."""
    path = Path(path)
    if path.suffix == ".gltf":
        return _gltf(path)
    if path.suffix != ".glb":
        raise ValueError(f"{path.name} is not a .glb or .gltf file")
    with open(path, "rb") as f:
        head = f.read(20)
        if len(head) < 20:
            raise ValueError(f"{path.name} is not a GLB (too short)")
        magic, _version, _length, chunk_length, chunk_type = struct.unpack("<IIIII", head)
        if magic != GLB_MAGIC or chunk_type != JSON_CHUNK:
            raise ValueError(f"{path.name} is not a GLB")
        return json.loads(f.read(chunk_length))


def _gltf(path: Path) -> dict:
    try:
        doc = json.loads(path.read_text())
    except (UnicodeDecodeError, json.JSONDecodeError) as broken:
        raise ValueError(f"{path.name} is not glTF JSON") from broken
    if not isinstance(doc, dict) or "asset" not in doc:
        raise ValueError(f"{path.name} is not glTF JSON")
    return doc


def node_names(doc: dict) -> set[str]:
    return {node["name"] for node in doc.get("nodes", []) if node.get("name")}


def role_of(clip_name: str) -> str | None:
    """The role a clip of this name plays, or None."""
    for role, pattern in ROLES.items():
        if pattern.search(clip_name) and not (role in NOT_ROLE and NOT_ROLE[role].search(clip_name)):
            return role
    return None


def roles(doc: dict) -> set[str]:
    found = {role_of(animation.get("name", "")) for animation in doc.get("animations", [])}
    return found - {None}
