"""`new world <id>` in a world folder that is already there (the lead writes the casting and picture sheets first):
it works while the folder holds no world.json, and keeps every file in it. On a copy of the real content in tmp_path."""

import io
import json
import shutil
from pathlib import Path

import pytest

from game.config import REPO
from game.content.__main__ import main as content_main
from game.content.load import every_campaign

CONTENT = Path(REPO) / "content"


@pytest.fixture
def content_copy(tmp_path) -> Path:
    target = tmp_path / "content"
    shutil.copytree(CONTENT, target)
    return target


def run(content_copy: Path, *argv) -> tuple[int, list[str]]:
    out = io.StringIO()
    code = content_main(["--content", str(content_copy), "--art", REPO, *argv], out)
    return code, out.getvalue().splitlines()


def test_new_world_starts_a_world_in_a_folder_that_holds_only_its_sheets(content_copy):
    folder = content_copy / "worlds" / "test-vale"
    folder.mkdir()
    sheet = '{"style": "a style", "pose": "a pose", "figures": {}}\n'
    (folder / "casting.json").write_text(sheet)
    (folder / "notes.txt").write_text("the lead's notes")
    code, lines = run(content_copy, "new", "world", "test-vale", "--act", "night-vigil")
    assert code == 0, lines
    assert json.loads((folder / "world.json").read_text())["acts"] == ["night-vigil"]
    assert (folder / "acts" / "night-vigil.json").is_file()
    assert (folder / "casting.json").read_text() == sheet
    assert (folder / "notes.txt").read_text() == "the lead's notes"
    assert ("test-vale", "night-vigil") in every_campaign(content_copy)


def test_a_folder_with_a_world_json_is_still_refused(content_copy):
    folder = content_copy / "worlds" / "test-vale"
    folder.mkdir()
    (folder / "world.json").write_text("{}")
    code, lines = run(content_copy, "new", "world", "test-vale")
    assert code == 1 and "already" in lines[0]
    assert (folder / "world.json").read_text() == "{}"


def test_an_act_file_already_in_the_folder_is_kept_and_refused(content_copy):
    folder = content_copy / "worlds" / "test-vale"
    (folder / "acts").mkdir(parents=True)
    (folder / "acts" / "night-vigil.json").write_text('{"id": "night-vigil"}')
    code, lines = run(content_copy, "new", "world", "test-vale", "--act", "night-vigil")
    assert code == 1 and "night-vigil.json" in lines[0]
    assert (folder / "acts" / "night-vigil.json").read_text() == '{"id": "night-vigil"}'
    assert not (folder / "world.json").exists()
