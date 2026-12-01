"""The content tools for many campaigns (docs/SPEC.md section 12): `new world`, `new act`, and `new item|person|zone`
with `--world` and `--act`, on a copy of the real content in tmp_path (nothing is written into content/ or art/)."""

import io
import json
import shutil
from pathlib import Path

import pytest

from game.config import REPO
from game.content.__main__ import main as content_main
from game.content.load import every_campaign, load

CONTENT = Path(REPO) / "content"
ACT_KEYS = {
    "id", "name", "overview", "tone", "cover", "intensity", "prologue", "opening", "house_rules", "public_facts",
    "zones", "levels", "companion", "people", "quests", "cutscenes", "ready_heroes",
}  # fmt: skip


@pytest.fixture
def content_copy(tmp_path) -> Path:
    target = tmp_path / "content"
    shutil.copytree(CONTENT, target)
    return target


def run(content_copy: Path, *argv) -> tuple[int, list[str]]:
    out = io.StringIO()
    code = content_main(["--content", str(content_copy), "--art", REPO, *argv], out)
    return code, out.getvalue().splitlines()


def test_new_world_writes_the_world_its_act_and_a_start_zone(content_copy):
    code, _ = run(content_copy, "new", "world", "test-vale", "--act", "night-vigil")
    assert code == 0
    world = content_copy / "worlds" / "test-vale"
    data = json.loads((world / "world.json").read_text())
    downs = json.loads((content_copy / "worlds" / "dappled-downs" / "world.json").read_text())
    assert data["id"] == "test-vale" and data["acts"] == ["night-vigil"]
    assert data["credits"] == downs["credits"]  # the SRD 5.2.1 attribution, as the Dappled Downs has it
    act = json.loads((world / "acts" / "night-vigil.json").read_text())
    assert ACT_KEYS <= set(act) and act["id"] == "night-vigil"
    assert act["zones"] == [{"zone": "test-vale-start", "opens": "start", "start": True}]
    assert (world / "zones" / "test-vale-start.json").is_file()
    assert every_campaign(content_copy)[-1] == ("test-vale", "night-vigil")
    content = load(content_copy, act="night-vigil")
    assert content.zones["test-vale-start"].spawns  # the start zone has hero spawns: a lobby can begin there


def test_after_new_world_the_check_lists_only_what_is_left_to_fill_in(content_copy):
    _, lines = run(content_copy, "new", "world", "test-vale", "--act", "night-vigil")
    assert lines[1] == "Fill in:"
    assert lines[2:] == [
        "- night-vigil: act night-vigil: the overview is empty: write it",
        "- night-vigil: act night-vigil: the tone is empty: write it",
        "- night-vigil: act night-vigil: the prologue is empty: write it",
        "- night-vigil: act night-vigil: the opening is empty: write it",
        "- night-vigil: act night-vigil: no ready heroes: name the heroes its lobby offers (content/heroes/)",
        "- night-vigil: act night-vigil: no cover: name the story card's painting (a file under art/)",
        "- night-vigil: zone test-vale-start: the kit index (content/kit/index.json) names no ground painting for it",
    ]
    code, checked = run(content_copy, "check")
    assert code == 1 and checked[:-1] == lines[2:]  # nothing of the first campaign: it is still sound


def test_new_world_without_an_act_names_its_act_after_the_world(content_copy):
    run(content_copy, "new", "world", "test-vale")
    assert ("test-vale", "test-vale-act-1") in every_campaign(content_copy)


def test_new_world_refuses_a_world_that_exists(content_copy):
    code, lines = run(content_copy, "new", "world", "dappled-downs")
    assert code == 1 and "already" in lines[0]


def test_new_act_adds_an_act_to_a_world_that_starts_in_its_first_zone(content_copy):
    run(content_copy, "new", "world", "test-vale", "--act", "night-vigil")
    code, lines = run(content_copy, "new", "act", "second-night", "--world", "test-vale")
    assert code == 0 and lines[1] == "Fill in:"
    world = json.loads((content_copy / "worlds" / "test-vale" / "world.json").read_text())
    assert world["acts"] == ["night-vigil", "second-night"]
    act = json.loads((content_copy / "worlds" / "test-vale" / "acts" / "second-night.json").read_text())
    assert act["zones"] == [{"zone": "test-vale-start", "opens": "start", "start": True}]
    assert all(line.startswith("- second-night: ") for line in lines[2:])


def test_new_act_refuses_an_act_id_of_another_world(content_copy):
    run(content_copy, "new", "world", "test-vale", "--act", "night-vigil")
    code, lines = run(content_copy, "new", "act", "runaway-bestiary", "--world", "test-vale")
    assert code == 1 and "already" in lines[0]


def test_new_zone_and_person_go_into_the_world_and_act_named(content_copy):
    run(content_copy, "new", "world", "test-vale", "--act", "night-vigil")
    assert run(content_copy, "new", "zone", "crypt", "--world", "test-vale", "--act", "night-vigil")[0] == 0
    assert (content_copy / "worlds" / "test-vale" / "zones" / "crypt.json").is_file()
    run(content_copy, "new", "person", "old-tom", "--world", "test-vale")  # the world's first act by default
    act = json.loads((content_copy / "worlds" / "test-vale" / "acts" / "night-vigil.json").read_text())
    assert [z["zone"] for z in act["zones"]] == ["test-vale-start", "crypt"]
    assert [p["id"] for p in act["people"]] == ["old-tom"] and act["people"][0]["zone"] == "test-vale-start"
    bestiary = json.loads((content_copy / "worlds" / "dappled-downs" / "acts" / "runaway-bestiary.json").read_text())
    assert "old-tom" not in {p["id"] for p in bestiary["people"]}


def test_a_zone_id_of_another_world_is_refused(content_copy):
    run(content_copy, "new", "world", "test-vale", "--act", "night-vigil")
    code, lines = run(content_copy, "new", "zone", "thimblewick", "--world", "test-vale")
    assert code == 1 and "already" in lines[0]


def test_an_unknown_world_or_act_is_refused(content_copy):
    assert run(content_copy, "new", "person", "old-tom", "--world", "nowhere")[0] == 1
    assert run(content_copy, "new", "person", "old-tom", "--act", "no-such-act")[0] == 1
