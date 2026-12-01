"""load(root) builds the frozen content from content/ (docs/contracts.md section 1)."""

import pytest

from game.content.load import ContentError, load
from game.content.model import Act, Content, Exit, Zone
from tests.content.conftest import edit


def test_load_gives_the_world_its_first_act_its_built_zones_catalogues_and_heroes(tree):
    content_root, _ = tree
    content = load(content_root)
    assert isinstance(content, Content) and isinstance(content.act, Act)
    assert content.world["id"] == "test-world" and content.act.id == "test-act"
    assert sorted(content.zones) == ["cave", "meadow"]  # the forest is not built
    assert set(content.figures) == {"kobold", "book", "ann"}
    assert content.items["pie"]["use"] == "food" and content.heroes["ann"]["name"] == "Ann"


def test_a_zone_has_its_grid_exits_objects_spawns_and_the_squares_under_its_sets(tree):
    content = load(tree[0])
    meadow = content.zones["meadow"]
    assert isinstance(meadow, Zone) and (meadow.width, meadow.height) == (8, 6)
    assert meadow.exits[(3, 3)] == Exit(cell=(3, 3), label="The cave (down the hole)", zone="cave", arrive=(2, 1))
    assert meadow.exits[(7, 2)].closed == "The forest is a chapter still to come."
    assert meadow.objects[(5, 1)]["name"] == "The old stump"
    assert meadow.spawns == ((1, 3), (2, 3))
    assert meadow.blocked == frozenset({(5, 1)}) and meadow.under_sets == frozenset({(5, 1)})
    assert not meadow.walkable((5, 1))


def test_door_squares_that_touch_are_one_door(tree):
    content_root, _ = tree

    def add_door(zone):
        zone["rows"][4] = "#..++..#"
        zone["legend"]["+"] = "door"
        zone["doors"] = {"D5": {"name": "the double door", "lock": 12}}

    edit(content_root / "worlds" / "test-world" / "zones" / "meadow.json", add_door)
    door = load(content_root).zones["meadow"].doors[0]
    assert door.cells == ((3, 4), (4, 4)) and door.name == "the double door" and door.lock == 12


def test_a_person_gets_cells_as_squares_the_kind_numbers_and_the_model_looks(tree):
    people = load(tree[0]).act.people
    nib = people["nib"]
    assert nib.cell == (2, 1) and nib.model == "kobold" and nib.voice == "nib"
    assert nib.stats["hp"] == 5 and nib.stats["attacks"][0]["use"] == "claws"
    assert nib.looks == "a red kobold"
    assert nib.flees == {"when": "alone", "to": (3, 2), "exit": (3, 3), "then": {"zone": "cave", "cell": (3, 1)}}
    assert people["folio"].follows == "party" and people["folio"].stats["hp"] == 10


def test_a_person_may_override_the_kind_numbers_and_the_model_looks(tree):
    content_root, _ = tree

    def change(act):
        act["people"][1]["stats"] = {"hp": 9}
        act["people"][1]["looks"] = "a red kobold with a pie"

    edit(content_root / "worlds" / "test-world" / "acts" / "test-act.json", change)
    nib = load(content_root).act.people["nib"]
    assert nib.stats["hp"] == 9 and nib.stats["ac"] == 12 and nib.looks == "a red kobold with a pie"


def test_cutscene_stage_and_after_cells_become_squares(tree):
    content_root, _ = tree

    def change(act):
        act["cutscenes"][0]["stage"] = [{"who": "nib", "cell": "E3"}]
        act["cutscenes"][0]["after"] = [{"who": "nib", "walk": "C2"}]

    edit(content_root / "worlds" / "test-world" / "acts" / "test-act.json", change)
    scene = load(content_root).act.cutscenes[0]
    assert scene.stage == ({"who": "nib", "cell": (4, 2)},) and scene.after == ({"who": "nib", "walk": (2, 1)},)
    assert scene.lines[0]["by"] == "folio"


def test_a_missing_file_is_a_content_error_that_names_it(tree):
    content_root, _ = tree
    (content_root / "catalog" / "skins.json").unlink()
    with pytest.raises(ContentError, match="skins.json"):
        load(content_root)


def test_a_bad_cell_name_is_a_content_error(tree):
    content_root, _ = tree
    edit(
        content_root / "worlds" / "test-world" / "acts" / "test-act.json",
        lambda act: act["people"][1].update(cell="nowhere"),
    )
    with pytest.raises(ContentError, match="nib"):
        load(content_root)
