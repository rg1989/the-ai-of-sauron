"""The command lines: `python -m game` (build: the content check first, then the table and the server) and
`python -m game.content` (check; new item|person|zone|world|act)."""

import io
import json
import shutil
import threading
import urllib.request
from pathlib import Path

import pytest

from game.__main__ import build
from game.config import REPO, Config
from game.content.__main__ import main as content_main

CONTENT = Path(REPO) / "content"


@pytest.fixture
def content_copy(tmp_path) -> Path:
    target = tmp_path / "content"
    shutil.copytree(CONTENT, target)
    return target


def env_for(tmp_path, **more) -> dict:
    return {"DM_SAVES": str(tmp_path / "saves"), "VOICE": "off", "DM_PORT": "0", "ZAI_API_KEY": "", **more}


def test_dm_saves_moves_only_the_saves():
    config = Config.from_env({"DM_SAVES": "/tmp/x/saves"})
    assert config.saves == "/tmp/x/saves" and config.content == str(CONTENT)


def test_build_checks_the_content_then_serves_the_table_without_a_key(tmp_path):
    out = io.StringIO()
    built = build(Config.from_env(env_for(tmp_path)), out)
    assert built is not None, out.getvalue()
    table, server = built
    try:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        port = server.server_address[1]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/state", timeout=5) as answer:
            state = json.loads(answer.read())
        assert state["phase"] == "menu" and state["figures"] == []  # a fresh server is in the menu (SPEC 5b)
    finally:
        server.shutdown()
        server.server_close()
        table.stop()
        table.speaker.close(5)


def test_build_stops_on_content_problems_and_prints_them(tmp_path):
    shutil.copytree(CONTENT, tmp_path / "content")
    for name in ("art", "data", "web"):
        (tmp_path / name).symlink_to(Path(REPO) / name)
    items = tmp_path / "content" / "catalog" / "items.json"
    data = json.loads(items.read_text())
    data["pie"]["skin"] = "no-such-skin"
    items.write_text(json.dumps(data))
    out = io.StringIO()
    assert build(Config.from_env(env_for(tmp_path), root=str(tmp_path)), out) is None
    assert "no-such-skin" in out.getvalue()


def test_build_stops_on_a_problem_of_a_second_campaign_and_names_it(tmp_path):
    shutil.copytree(CONTENT, tmp_path / "content")
    for name in ("art", "data", "web"):
        (tmp_path / name).symlink_to(Path(REPO) / name)
    new_world = ["--content", str(tmp_path / "content"), "--art", REPO, "new", "world", "test-vale", "--act", "vigil"]
    assert content_main(new_world, io.StringIO()) == 0
    out = io.StringIO()
    assert build(Config.from_env(env_for(tmp_path), root=str(tmp_path)), out) is None
    problems = [line for line in out.getvalue().splitlines() if line.startswith("- ")]
    assert problems and all(line.startswith("- vigil: ") for line in problems), problems


def test_content_check_says_the_content_is_sound():
    out = io.StringIO()
    assert content_main(["check"], out) == 0
    assert "sound" in out.getvalue()


def test_new_item_writes_an_entry_that_passes_the_check(content_copy):
    out = io.StringIO()
    assert content_main(["--content", str(content_copy), "--art", REPO, "new", "item", "lucky-acorn"], out) == 0
    assert "passes the content check" in out.getvalue()
    items = json.loads((content_copy / "catalog" / "items.json").read_text())
    assert items["lucky-acorn"]["name"] == "lucky acorn"


def test_new_person_says_what_to_fill_in(content_copy):
    out = io.StringIO()
    content_main(["--content", str(content_copy), "--art", REPO, "new", "person", "old-tom"], out)
    text = out.getvalue()
    assert "Fill in:" in text and "model" in text and "voice" in text


def test_new_zone_writes_a_zone_the_act_opens(content_copy):
    out = io.StringIO()
    assert content_main(["--content", str(content_copy), "--art", REPO, "new", "zone", "mill-yard"], out) == 0
    assert (content_copy / "worlds" / "dappled-downs" / "zones" / "mill-yard.json").is_file()
    # the board loads the ground painting the kit index names: a new zone has none yet (LESSONS R7)
    assert out.getvalue().splitlines()[1:] == [
        "Fill in:",
        "- runaway-bestiary: zone mill-yard: the kit index (content/kit/index.json) names no ground painting for it",
    ]


def test_new_refuses_an_id_that_exists(content_copy):
    out = io.StringIO()
    assert content_main(["--content", str(content_copy), "--art", REPO, "new", "item", "pie"], out) == 1
    assert "already" in out.getvalue()
