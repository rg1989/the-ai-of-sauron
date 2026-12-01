"""Many campaigns (docs/SPEC.md section 3): every act of every world is a campaign, its id the act's id.

every_campaign(root) lists each (world, act), the worlds by folder name and each world's acts in its order;
load(root, world, act) loads one; load_all loads them all with the problems of each, and check_all checks each,
every problem line naming its campaign. An act id or a zone id in two worlds is a problem.
"""

import json
from pathlib import Path

import pytest

from game.content.library import check_all, load_all
from game.content.load import ContentError, every_campaign, load
from tests.content.conftest import edit, write_json


def add_world(content_root: Path, world_id: str = "vale", acts=("vigil", "vow"), zone: str = "field") -> Path:
    """A second world in the tree: each act a copy of the test act that starts in one zone, a copy of the meadow."""
    world = content_root / "worlds" / world_id
    write_json(world / "world.json", {"id": world_id, "name": "The Vale", "acts": list(acts), "credits": {}})
    first = content_root / "worlds" / "test-world"
    act = json.loads((first / "acts" / "test-act.json").read_text())
    for act_id in acts:
        write_json(world / "acts" / f"{act_id}.json", {**act, "id": act_id, "name": act_id.title(), "zones": []})
        edit(world / "acts" / f"{act_id}.json", lambda a: a["zones"].append({"zone": zone, "start": True}))
    meadow = json.loads((first / "zones" / "meadow.json").read_text())
    write_json(world / "zones" / f"{zone}.json", {**meadow, "id": zone, "exits": {}})
    return world


def test_every_campaign_lists_each_act_of_each_world_in_order(tree):
    add_world(tree[0])
    assert every_campaign(tree[0]) == [("test-world", "test-act"), ("vale", "vigil"), ("vale", "vow")]


def test_load_defaults_to_the_first_world_and_its_first_act(tree):
    add_world(tree[0])
    content = load(tree[0])
    assert content.world["id"] == "test-world" and content.act.id == "test-act"


def test_load_takes_the_world_and_the_act(tree):
    add_world(tree[0])
    content = load(tree[0], "vale", "vow")
    assert content.world["id"] == "vale" and content.act.id == "vow" and sorted(content.zones) == ["field"]
    assert set(content.figures) == {"kobold", "book", "ann"}  # the catalogues are shared by every world


def test_load_finds_the_world_of_an_act(tree):
    add_world(tree[0])
    assert load(tree[0], act="vigil").world["id"] == "vale"


def test_load_refuses_an_act_its_world_does_not_list(tree):
    add_world(tree[0])
    with pytest.raises(ContentError, match="vow"):
        load(tree[0], "test-world", "vow")


def test_load_all_gives_each_campaign_by_its_act_id_in_order(tree):
    add_world(tree[0])
    contents, problems = load_all(tree[0])
    assert problems == []
    assert list(contents) == ["test-act", "vigil", "vow"]
    assert contents["vow"].act.id == "vow" and contents["test-act"].world["id"] == "test-world"


def test_an_act_id_in_two_worlds_is_a_problem(tree):
    add_world(tree[0], acts=("test-act",))
    contents, problems = load_all(tree[0])
    assert problems == ["act test-act: it is in two worlds (test-world and vale); an act id is unique over all worlds"]
    assert contents["test-act"].world["id"] == "test-world"


def test_a_zone_id_in_two_worlds_is_a_problem(tree):
    add_world(tree[0], zone="meadow")
    _, problems = load_all(tree[0])
    assert problems == [
        "zone meadow: it is in two worlds (test-world and vale); a zone id is unique over all worlds"
        " (the kit index names a zone's ground by its id)"
    ]


def test_a_campaign_that_cannot_load_is_named_and_the_others_load(tree):
    world = add_world(tree[0])
    (world / "acts" / "vow.json").write_text("{ not json")
    contents, problems = load_all(tree[0])
    assert list(contents) == ["test-act", "vigil"]
    assert len(problems) == 1 and problems[0].startswith("vow: ") and "not JSON" in problems[0]


def test_no_world_at_all_is_a_problem(tmp_path):
    (tmp_path / "worlds").mkdir()
    contents, problems = load_all(tmp_path)
    assert contents == {} and problems == [f"no world in {tmp_path / 'worlds'}"]


def test_check_all_names_the_campaign_on_each_line(tree):
    content_root, art = tree
    add_world(content_root, acts=("vigil",))
    contents, _ = load_all(content_root)
    problems = check_all(contents, art)
    assert problems  # the vigil's people stand in zones its world does not have
    assert all(line.startswith("vigil: ") for line in problems), problems


def test_a_problem_of_every_campaign_is_listed_once(tree):
    content_root, art = tree
    add_world(content_root, acts=("vigil",))
    edit(content_root / "catalog" / "items.json", lambda items: items["pie"].update(skin="no-such-skin"))
    contents, _ = load_all(content_root)
    shared = [line for line in check_all(contents, art) if "item pie" in line]
    assert len(shared) == 1 and shared[0].startswith("every campaign: ")


def test_one_campaign_names_itself_on_each_problem(tree):
    content_root, art = tree
    edit(content_root / "catalog" / "items.json", lambda items: items["pie"].update(skin="no-such-skin"))
    contents, _ = load_all(content_root)
    shared = [line for line in check_all(contents, art) if "no-such-skin" in line]
    assert shared and all(line.startswith("test-act: ") for line in shared)
