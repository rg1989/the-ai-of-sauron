"""Fakes of tools.figures: a fake HTTP layer that plays Tripo and Gemini from scripted answers, a casting sheet and
roots in tmp_path. No test calls a network, and no test writes into art/, recordings/ or docs/."""

import base64
import json
import struct
from pathlib import Path

import pytest

from tools.figures.roots import Roots

STYLE = "A dark painting. "
POSE = "Pose: an A-pose, hands empty."
SHEET = {
    "style": STYLE,
    "pose": POSE,
    "figures": {
        "lord": {"name": "the lord", "look": "A pale lord. ", "rig": "biped", "clips": ["idle", "walk", "slash"]},
        "ilona": {
            "name": "Ilona",
            "look": "A pale woman. ",
            "rig": "biped",
            "clips": ["idle", "walk"],
            "size": "medium",
            "tall": 0.95,
        },
        "wolf": {"name": "the wolf", "look": "A grey wolf. ", "rig": "quadruped", "clips": ["walk"], "tall": 0.8},
    },
}
JPEG = b"\xff\xd8\xff\xe0 a jpeg"


class FakeWeb:
    """Tripo's v3 API and Gemini's generateContent, as scripted answers. Every call is kept in `calls`."""

    def __init__(self, balance=1000.0):
        self.balance = balance
        self.calls = []
        self.tasks = {}
        self.polls = {}  # task type -> the statuses its task shows, poll after poll (then success)
        self.outputs = {"animate_rig_check": {"riggable": True, "rig_type": "biped"}}
        self.fail = set()  # task types whose task ends "failed"
        self.on_send = None  # called with (path, body) when a task is sent
        self.files = {}  # url -> bytes a download returns
        self.lost = set()  # urls that no longer answer
        self.gemini = []  # the answers of generateContent, in order
        self.next_id = 0

    # ---------------------------------------------------------------- the Web protocol
    def send(self, method, url, headers, data=None):
        path = url.split("/v3", 1)[-1] if "tripo3d" in url else url
        self.calls.append((method, path, headers, data))
        if "generativelanguage" in url:
            return self._paint(data)
        answer = self._tripo(method, path, data)
        return json.dumps({"code": 0, "data": answer}).encode()

    def fetch(self, url):
        self.calls.append(("FETCH", url, {}, None))
        if url in self.lost:
            raise OSError("the link has died")
        return self.files[url]

    # ---------------------------------------------------------------- Tripo
    def _tripo(self, method, path, data):
        if path == "/account/balance":
            return {"balance": self.balance, "frozen": 0}
        if path == "/files":
            return {"file_token": "file_token_1"}
        if path.startswith("/tasks/"):
            return self._poll(path.rsplit("/", 1)[1])
        return self._create(path, json.loads(data))

    def _create(self, path, body):
        kind, cost = {
            "/generation/image-to-model": ("image_to_model", 40),
            "/generation/text-to-model": ("text_to_model", 30),
            "/animations/rig-check": ("animate_rig_check", 0),
            "/animations/rig": ("animate_rig", 25),
            "/animations/retarget": ("animate_retarget", 10 * len(body.get("animations", []))),
        }[path]
        if self.on_send:
            self.on_send(path, body)
        self.next_id += 1
        task_id = f"task-{self.next_id}-{kind}"
        self.balance -= cost
        self.tasks[task_id] = {"kind": kind, "cost": cost, "body": body, "seen": 0}
        return {"task_id": task_id}

    def add_task(self, task_id, kind, cost=40, body=None):
        """A task an earlier run sent (Tripo has it; this run never sends it)."""
        self.tasks[task_id] = {"kind": kind, "cost": cost, "body": body or {}, "seen": 0}

    def _poll(self, task_id):
        task = self.tasks[task_id]
        statuses = self.polls.get(task["kind"], [])
        status = statuses[task["seen"]] if task["seen"] < len(statuses) else "success"
        task["seen"] += 1
        if status == "success" and task["kind"] in self.fail:
            status = "failed"
        output = dict(self.outputs.get(task["kind"], {}))
        if status == "success" and task["kind"] != "animate_rig_check":
            url = f"https://files.example/{task_id}.glb"
            self.files.setdefault(url, f"glb of {task_id}".encode())
            output["model_url"] = url
        return {
            "task_id": task_id,
            "type": task["kind"],
            "status": status,
            "output": output,
            "credits_consumed": task["cost"],
        }

    def sent(self, path):
        return [c for c in self.calls if c[0] == "POST" and c[1] == path]

    # ---------------------------------------------------------------- Gemini
    def _paint(self, data):
        answer = self.gemini.pop(0) if self.gemini else picture_answer()
        if isinstance(answer, Exception):
            raise answer
        return json.dumps(answer).encode()


def picture_answer(image=JPEG):
    part = {"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(image).decode()}}
    usage = {"candidatesTokenCount": 1680, "thoughtsTokenCount": 900, "promptTokenCount": 300}
    return {
        "candidates": [{"content": {"parts": [{"text": "thinking", "thought": True}, part]}}],
        "usageMetadata": usage,
    }


@pytest.fixture
def roots(tmp_path) -> Roots:
    content = tmp_path / "content"
    world = content / "worlds" / "vale"
    world.mkdir(parents=True)
    (world / "casting.json").write_text(json.dumps(SHEET))
    (content / "catalog").mkdir()
    (content / "catalog" / "figures.json").write_text(
        json.dumps({"old/roman": {"file": "x", "looks": "a man"}}, indent=1) + "\n"
    )
    spend = tmp_path / "docs" / "spend.md"
    spend.parent.mkdir()
    spend.write_text("# Spend\n\n## a job\n\nSome words.\n")
    return Roots(content=content, art=tmp_path / "art", spend=spend, recordings=tmp_path / "recordings")


@pytest.fixture
def web() -> FakeWeb:
    return FakeWeb()


def painted(roots: Roots, world: str, fid: str) -> Path:
    path = roots.painting(world, fid)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(JPEG)
    return path


def glb_bytes(doc: dict, binary: bytes = b"") -> bytes:
    text = json.dumps(doc).encode()
    text += b" " * (-len(text) % 4)
    binary += b"\0" * (-len(binary) % 4)
    chunks = struct.pack("<II", len(text), 0x4E4F534A) + text
    if binary:
        chunks += struct.pack("<II", len(binary), 0x004E4942) + binary
    return struct.pack("<III", 0x46546C67, 2, 12 + len(chunks)) + chunks


MIXAMO = ["mixamorig:Hips", "mixamorig:Spine2", "mixamorig:Head", "mixamorig:RightHand", "mixamorig:LeftHand"]


def rigged_doc(clips=("idle", "slash", "walk"), bones=MIXAMO) -> dict:
    nodes = [{"name": name} for name in bones] + [{"name": "body", "mesh": 0, "skin": 0}]
    material = {
        "name": "m",
        "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicRoughnessTexture": {"index": 1}},
        "normalTexture": {"index": 1},
    }
    return {
        "asset": {"version": "2.0"},
        "nodes": nodes,
        "skins": [{"joints": list(range(len(bones)))}],
        "meshes": [{"primitives": []}],
        "materials": [material],
        "animations": [{"name": name, "channels": [], "samplers": []} for name in clips],
    }
