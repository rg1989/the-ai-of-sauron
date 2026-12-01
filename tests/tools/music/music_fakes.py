"""Fakes of tools.music: a whole small tree in tmp_path (a world with a music sheet, a zone, an act; the old game's
archive with its index; an empty library; a spend file and a credits file) and a fake HTTP layer that plays Lyria
from scripted answers. No test calls a network, and no test writes into music/, recordings/ or docs/."""

import base64
import json

import pytest

from tools.music.deps import Deps
from tools.music.roots import Roots

TONE = "Grave gothic horror."
SHEET = {
    "tone": TONE,
    "tracks": {
        "village-grim": {"kind": "music", "place": "village", "mood": "grim", "from": "village/grim"},
        "village-combat": {
            "kind": "music",
            "place": "village",
            "mood": "combat",
            "from": "battlefield/combat/combat-dread",
        },
        "village-dread": {
            "kind": "music",
            "place": "village",
            "mood": "dread",
            "prompt": "A village holds its breath.",
        },
        "inn-warm": {"kind": "music", "place": "tavern", "mood": "warm", "prompt": "A fiddle by a fire."},
        "winter-wind": {"kind": "ambience", "prompt": "Wind over snow."},
    },
}
ZONE = {
    "id": "hamlet",
    "name": "Hamlet",
    "width": 8,
    "height": 6,
    "rows": ["........", ".####...", ".#__#...", ".#__+...", ".####...", "........"],
    "legend": {".": "grass", "#": "wall", "_": "floor-wood", "+": "door"},
    "music": {"place": "village", "explore": "grim", "danger": "dread", "fight": "combat"},
    "ambience": "winter-wind",
    "places": [
        {"name": "The inn", "at": "C3", "music": {"place": "tavern", "explore": "warm"}, "ambience": "hearth"},
        {"name": "The green", "at": "G6"},
    ],
    "diorama": {"buildings": [{"id": "inn", "recipe": "inn", "box": [1, 1, 4, 4]}]},
}
ACT = {"id": "the-call", "cutscenes": [{"id": "the-lord", "music": {"place": "themes", "mood": "lord"}}]}
INDEX = [
    {"file": "village/grim/village-grim-1.mp3", "place": "village", "mood": "grim", "prompt": "Place: village. Grim."},
    {"file": "battlefield/combat/combat-dread.mp3", "place": "battlefield", "mood": "combat", "prompt": "Dark choir."},
    {"file": "battlefield/combat/combat-reel.mp3", "place": "battlefield", "mood": "combat", "prompt": "A reel."},
]
CREDITS = "# Credits\n\n## Something else\n\nWords.\n"


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1))


def put_track(root, rel: str, data: bytes = b"ID3 old"):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


@pytest.fixture
def mroots(tmp_path) -> Roots:
    roots = Roots(
        content=tmp_path / "content",
        music=tmp_path / "music",
        archive=tmp_path / "archive" / "music",
        spend=tmp_path / "docs" / "spend.md",
        credits=tmp_path / "docs" / "CREDITS.md",
        recordings=tmp_path / "rec",
    )
    world = roots.content / "worlds" / "vale"
    write_json(world / "music.json", SHEET)
    write_json(world / "zones" / "hamlet.json", ZONE)
    write_json(world / "acts" / "the-call.json", ACT)
    write_json(roots.archive / "index.json", INDEX)
    for entry in INDEX:
        put_track(roots.archive, entry["file"])
    roots.music.mkdir()
    roots.spend.parent.mkdir()
    roots.spend.write_text("# Spend\n\n## gothic music\n\nSome words.\n")
    roots.credits.write_text(CREDITS)
    return roots


class FakeLyria:
    """generateContent as scripted answers (a track each by default). Every call is kept in `calls`."""

    def __init__(self):
        self.calls = []
        self.answers = []  # in order; an Exception is raised; empty: a track

    def send(self, method, url, headers, data=None):
        self.calls.append((method, url, headers, data))
        answer = self.answers.pop(0) if self.answers else track_answer(b"ID3 made")
        if isinstance(answer, Exception):
            raise answer
        return json.dumps(answer).encode()

    def fetch(self, url):
        raise AssertionError("the music tool fetches nothing")

    def texts(self):
        return [json.loads(call[3])["contents"][0]["parts"][0]["text"] for call in self.calls]


def track_answer(audio: bytes) -> dict:
    part = {"inlineData": {"mimeType": "audio/mpeg", "data": base64.b64encode(audio).decode()}}
    return {"candidates": [{"content": {"parts": [part]}}]}


def no_track_answer() -> dict:
    return {"candidates": [{"content": {"parts": [{"text": "no"}]}, "finishReason": "SAFETY"}]}


@pytest.fixture
def lyria() -> FakeLyria:
    return FakeLyria()


def deps_of(roots: Roots, web, said: list, env=None) -> Deps:
    return Deps(
        roots=roots,
        web=web,
        env={"GEMINI_API_KEY": "g"} if env is None else env,
        say=said.append,
        now=lambda: "2026-11-19 12:00",
    )
