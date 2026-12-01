"""Static files: which URL maps to which file, its type and cache, and what is never served."""

import os

import pytest

from game.config import Config
from game.server.files import DAY, NO_STORE, resolve


@pytest.fixture
def config(tmp_path) -> Config:
    files = {
        "web/index.html": "<html>",
        "web/js/net/api.js": "export {}",
        "web/css/app.css": "body{}",
        "web/notes.txt": "plain",
        "art/models/nib.glb": "glb",
        "art/cutscenes/toll.jpg": "jpg",
        "music/town.mp3": "mp3",
        "content/kit/sets.json": "{}",
        "content/catalog/figures.json": "{}",
        "content/worlds/dappled-downs/world.json": "{}",
        "content/worlds/dappled-downs/acts/runaway-bestiary.json": "{}",
        "content/worlds/dappled-downs/zones/thimblewick.json": "{}",
        "secret.txt": "nope",
    }
    for rel, text in files.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return Config.from_env({}, root=str(tmp_path))


def found(config: Config, url: str) -> tuple[str, str, str]:
    hit = resolve(config, url)
    assert hit is not None, url
    path, ctype, cache = hit
    return os.path.relpath(path, config.root), ctype, cache


def test_the_root_is_the_page(config):
    assert found(config, "/") == ("web/index.html", "text/html; charset=utf-8", NO_STORE)
    assert found(config, "/index.html")[0] == "web/index.html"


def test_web_files_have_their_types_and_no_cache(config):
    assert found(config, "/js/net/api.js") == ("web/js/net/api.js", "text/javascript; charset=utf-8", NO_STORE)
    assert found(config, "/css/app.css")[1] == "text/css; charset=utf-8"


def test_art_and_music_are_cached_a_day(config):
    assert found(config, "/art/models/nib.glb") == ("art/models/nib.glb", "model/gltf-binary", DAY)
    assert found(config, "/art/cutscenes/toll.jpg")[1] == "image/jpeg"
    assert found(config, "/music/town.mp3") == ("music/town.mp3", "audio/mpeg", DAY)


def test_content_is_served_only_from_the_kit_the_catalog_and_zones(config):
    assert found(config, "/content/kit/sets.json") == ("content/kit/sets.json", "application/json", NO_STORE)
    assert found(config, "/content/catalog/figures.json")[0] == "content/catalog/figures.json"
    assert found(config, "/content/worlds/dappled-downs/zones/thimblewick.json")[0].endswith("thimblewick.json")


def test_acts_and_the_world_hold_secrets_and_are_never_served(config):
    assert resolve(config, "/content/worlds/dappled-downs/world.json") is None
    assert resolve(config, "/content/worlds/dappled-downs/acts/runaway-bestiary.json") is None
    assert resolve(config, "/content/worlds/dappled-downs/zones/../acts/runaway-bestiary.json") is None
    assert resolve(config, "/content/worlds/dappled-downs/zones/%2e%2e/world.json") is None
    assert resolve(config, "/content/worlds/../catalog/figures.json") is None


def test_nothing_outside_its_folder_is_served(config):
    assert resolve(config, "/../secret.txt") is None
    assert resolve(config, "/art/../secret.txt") is None
    assert resolve(config, "/%2e%2e/secret.txt") is None
    assert resolve(config, "/content/kit/../../secret.txt") is None


def test_a_symlink_out_of_its_folder_is_not_served(config):
    os.symlink(os.path.join(config.root, "secret.txt"), os.path.join(config.web, "link.json"))
    assert resolve(config, "/link.json") is None


def test_unknown_types_folders_and_missing_files_are_not_served(config):
    assert resolve(config, "/notes.txt") is None
    assert resolve(config, "/js") is None
    assert resolve(config, "/js/missing.js") is None
    assert resolve(config, "/a\x00b.js") is None
