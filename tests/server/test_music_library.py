"""The music library the page chooses a zone's track from: GET /music/library.json lists every track of
music/<place>/<mood>/ (the old game's layout), so the page needs no list of its own. A missing music folder lists
nothing (the page is then silent; the content check says which zone lacks its tracks)."""

import io
import json

import pytest

from game.config import Config
from game.server.files import NO_STORE, resolve, send
from game.server.music_library import LIBRARY_URL, library


@pytest.fixture
def config(tmp_path) -> Config:
    for rel in (
        "music/title/title-theme.mp3",
        "music/village/grim/village-grim-1.mp3",
        "music/village/grim/village-grim-2.mp3",
        "music/village/grim/notes.txt",
        "music/tavern/grim/tavern-grim-1.mp3",
        "music/crypt/dread/deeper/x.mp3",
        "web/index.html",
    ):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x")
    return Config.from_env({}, root=str(tmp_path))


def test_the_library_lists_each_place_and_mood_folder_with_its_tracks(config):
    assert library(config.music) == {
        "tavern/grim": ["/music/tavern/grim/tavern-grim-1.mp3"],
        "village/grim": ["/music/village/grim/village-grim-1.mp3", "/music/village/grim/village-grim-2.mp3"],
    }


def test_a_missing_music_folder_lists_nothing(tmp_path):
    assert library(str(tmp_path / "no-music")) == {}


class FakeHandler:
    command = "GET"

    def __init__(self):
        self.status = None
        self.headers = {}
        self.wfile = io.BytesIO()

    def send_response(self, status):
        self.status = status

    def send_header(self, name, value):
        self.headers[name] = value

    def end_headers(self):
        pass


def test_the_page_gets_the_library_as_json_never_cached(config):
    hit = resolve(config, LIBRARY_URL)
    assert hit is not None and hit[1:] == ("application/json", NO_STORE)
    handler = FakeHandler()
    send(handler, hit)
    assert handler.status == 200
    assert json.loads(handler.wfile.getvalue())["tavern/grim"] == ["/music/tavern/grim/tavern-grim-1.mp3"]
    assert handler.headers["Content-Length"] == str(len(handler.wfile.getvalue()))


def test_a_track_is_still_served_as_a_file(config):
    path, ctype, _ = resolve(config, "/music/village/grim/village-grim-1.mp3")
    assert ctype == "audio/mpeg" and path.endswith("village-grim-1.mp3")
