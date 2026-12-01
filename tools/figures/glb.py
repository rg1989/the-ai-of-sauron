"""A GLB's JSON, read and rewritten in place of its first chunk (the binary chunk is kept as it is).

read_json(path) -> dict                 the glTF JSON of a .glb (game/content/glb.py model_json)
with_json(data, doc) -> bytes           the same GLB with this JSON
colour_only(doc) -> doc                 only the base colour map: no normal, metal-rough or occlusion map,
                                        metalness 0, roughness 0.85 (the old make_models.py strip_maps)
joints(doc) -> [names]                  the bone names of every skin
clip_names(doc) -> [names]              the animations' names
"""

import json
import struct

from game.content.glb import model_json

GLB_MAGIC = 0x46546C67
JSON_CHUNK = 0x4E4F534A


def read_json(path) -> dict:
    return model_json(path)


def with_json(data: bytes, doc: dict) -> bytes:
    magic, version, _length = struct.unpack("<III", data[:12])
    size, kind = struct.unpack("<II", data[12:20])
    if magic != GLB_MAGIC or kind != JSON_CHUNK:
        raise ValueError("not a GLB file")
    rest = data[20 + size :]
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    head = struct.pack("<III", magic, version, 12 + 8 + len(text) + len(rest))
    return head + struct.pack("<II", len(text), JSON_CHUNK) + text + rest


def colour_only(doc: dict) -> dict:
    for material in doc.get("materials", []):
        pbr = material.setdefault("pbrMetallicRoughness", {})
        pbr.pop("metallicRoughnessTexture", None)
        pbr["metallicFactor"] = 0
        pbr["roughnessFactor"] = 0.85
        material.pop("normalTexture", None)
        material.pop("occlusionTexture", None)
    return doc


def joints(doc: dict) -> list[str]:
    nodes = doc.get("nodes", [])
    return [nodes[i].get("name", "") for skin in doc.get("skins", []) for i in skin.get("joints", [])]


def clip_names(doc: dict) -> list[str]:
    return [animation.get("name", "") for animation in doc.get("animations", [])]
