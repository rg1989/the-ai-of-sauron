"""Fakes of tools.pictures: a fake HTTP layer that plays Gemini from scripted answers, a picture sheet, a kit index
and roots in tmp_path. No test calls a network, and no test writes into art/, recordings/ or docs/."""

import base64
import json
import struct

import pytest

from tools.figures.deps import Deps
from tools.figures.roots import Roots

STYLE = "A dark painting."
GROUND_STYLE = "A flat plan, seen from above."
SHEET = {
    "act": "the-call",
    "style": STYLE,
    "cards": {
        "cover": {"kind": "cover", "aspect": "16:9", "text": "A lord at a door."},
        "rockfall": {"kind": "cutscene", "aspect": "16:9", "text": "Rocks fall on a road."},
        "inn-room": {"kind": "interlude", "aspect": "16:9", "text": "A warm room."},
        "ground-hamlet": {"kind": "ground", "aspect": "4:3", "style": GROUND_STYLE, "text": "Frozen earth."},
    },
}
# The kit index as the repository writes it: json.dumps(indent=1) and a newline.
INDEX = {"version": 1, "pieces": {"well": {"file": "pieces/well.png"}}, "grounds": {"old": {"file": "grounds/old.jpg"}}}


def jpeg(width: int = 2752, height: int = 1536) -> bytes:
    """The head of a baseline JPEG: SOI, an APP0 segment, then SOF0 with the size, then the end."""
    app0 = b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    sof0 = b"\xff\xc0" + struct.pack(">HBHHB", 11, 8, height, width, 1) + b"\x01\x11\x00"
    return b"\xff\xd8" + app0 + sof0 + b"\xff\xd9"


class FakeGemini:
    """generateContent as scripted answers (a picture each by default). Every call is kept in `calls`."""

    def __init__(self):
        self.calls = []
        self.answers = []  # answers in order; an Exception is raised; empty: a 2752 x 1536 picture

    def send(self, method, url, headers, data=None):
        self.calls.append((method, url, headers, data))
        answer = self.answers.pop(0) if self.answers else picture_answer(jpeg())
        if isinstance(answer, Exception):
            raise answer
        return json.dumps(answer).encode()

    def fetch(self, url):
        raise AssertionError("the picture tool fetches nothing")

    def bodies(self):
        return [json.loads(call[3]) for call in self.calls]


def picture_answer(image: bytes) -> dict:
    part = {"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(image).decode()}}
    usage = {"candidatesTokenCount": 1680, "thoughtsTokenCount": 900}
    return {"candidates": [{"content": {"parts": [{"text": "hm", "thought": True}, part]}}], "usageMetadata": usage}


def no_picture_answer() -> dict:
    return {"candidates": [{"content": {"parts": [{"text": "I cannot paint that."}]}, "finishReason": "SAFETY"}]}


def write_sheet(roots: Roots, sheet: dict, world: str = "vale") -> None:
    path = roots.content / "worlds" / world / "pictures.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sheet, indent=1))


@pytest.fixture
def proots(tmp_path) -> Roots:
    content = tmp_path / "content"
    roots = Roots(
        content=content, art=tmp_path / "art", spend=tmp_path / "docs" / "spend.md", recordings=tmp_path / "rec"
    )
    write_sheet(roots, SHEET)
    (content / "kit").mkdir(parents=True)
    (content / "kit" / "index.json").write_text(json.dumps(INDEX, indent=1) + "\n")
    roots.spend.parent.mkdir()
    roots.spend.write_text("# Spend\n\n## a job\n\nSome words.\n")
    return roots


@pytest.fixture
def gweb() -> FakeGemini:
    return FakeGemini()


def deps_of(roots: Roots, web, said: list, env=None) -> Deps:
    return Deps(
        roots=roots,
        web=web,
        env={"GEMINI_API_KEY": "g"} if env is None else env,
        say=said.append,
        sleep=lambda _s: None,
        now=lambda: "2026-11-19 12:00",
    )


def card_file(roots: Roots, card: str, act: str = "the-call"):
    return roots.art / "cutscenes" / act / f"{card}.jpg"


def ground_file(roots: Roots, name: str = "hamlet.jpg"):
    return roots.art / "kit" / "grounds" / name


def painted(path, data: bytes | None = None):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data or jpeg())
    return path
