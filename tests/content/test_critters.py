"""Critters (docs/decisions.md section 7): content/catalog/critters.json and a zone's `critters` key. The check
refuses a kind the catalogue does not have, a model file that is missing (rule 2), a clip the file does not have,
a move the board cannot play, and a kind whose ground the zone does not have."""

import json
from pathlib import Path

from game.content import check_critters, critters
from game.content.check import check
from game.content.load import load
from tests.content.conftest import edit, write_glb, write_json

REPO = Path(__file__).resolve().parents[2]
RAT = {
    "file": "art/vendor/test-pack/rat.glb",
    "size": 0.3,
    "front": 0,
    "moves": "scurry",
    "on": ["grass"],
    "near": ["wall"],
    "clips": {"rest": "Rat_Idle", "move": "Rat_Run"},
}


def with_rats(tree, count=2) -> None:
    content, art = tree
    write_json(content / "catalog" / "critters.json", {"rat": dict(RAT)})
    write_glb(art / RAT["file"], ["Body"], ["Rat_Idle", "Rat_Run"])
    meadow = content / "worlds" / "test-world" / "zones" / "meadow.json"
    edit(meadow, lambda zone: zone.update(critters={"rat": count}))


def problems(tree) -> list[str]:
    content, art = tree
    return check_critters.problems(load(content), art)


def test_a_zone_with_rats_from_the_catalogue_passes(tree):
    with_rats(tree)
    assert problems(tree) == []
    content, art = tree
    assert check(load(content), art) == []


def test_the_zone_and_the_catalogue_are_read(tree):
    with_rats(tree, 3)
    loaded = load(tree[0])
    assert critters.in_zone(loaded, "meadow") == {"rat": 3}
    assert critters.in_zone(loaded, "cave") == {}
    assert critters.catalogue(loaded)["rat"]["moves"] == "scurry"


def test_no_catalogue_and_no_critters_is_fine(tree):
    assert problems(tree) == []


def test_a_kind_not_in_the_catalogue_is_refused(tree):
    with_rats(tree)
    meadow = tree[0] / "worlds" / "test-world" / "zones" / "meadow.json"
    edit(meadow, lambda zone: zone.update(critters={"rat": 2, "dragon": 1}))
    assert problems(tree) == ["zone meadow: critter dragon is not in content/catalog/critters.json"]


def test_a_missing_model_file_is_refused(tree):
    with_rats(tree)
    (tree[1] / RAT["file"]).unlink()
    assert problems(tree) == [f"critter rat: file {RAT['file']} is missing"]


def test_a_clip_the_file_does_not_have_is_refused(tree):
    with_rats(tree)
    edit(tree[0] / "catalog" / "critters.json", lambda cat: cat["rat"]["clips"].update(move="Rat_Fly"))
    assert problems(tree) == [f"critter rat: clip Rat_Fly is not in {RAT['file']}"]


def test_a_move_the_board_cannot_play_is_refused(tree):
    with_rats(tree)
    edit(tree[0] / "catalog" / "critters.json", lambda cat: cat["rat"].update(moves="swim"))
    assert problems(tree) == ["critter rat: moves must be one of hop, scurry (not swim)"]


def test_a_size_and_ground_are_needed(tree):
    with_rats(tree)
    edit(tree[0] / "catalog" / "critters.json", lambda cat: cat["rat"].update(size=0, on=[]))
    found = problems(tree)
    assert "critter rat: on must name at least one ground tile" in found
    assert "critter rat: size must be a number of squares above 0 and below 2" in found


def test_a_count_must_be_a_whole_number_above_zero(tree):
    with_rats(tree, 0)
    assert problems(tree) == ["zone meadow: critter rat count must be a whole number from 1 to 30"]


def test_a_zone_without_the_kinds_ground_is_refused(tree):
    with_rats(tree)
    cave = tree[0] / "worlds" / "test-world" / "zones" / "cave.json"
    edit(cave, lambda zone: zone.update(critters={"rat": 1}))
    assert problems(tree) == ["zone cave: no square of grass beside wall for critter rat"]


def test_the_real_critters_pass():
    content = load(REPO / "content")
    assert check_critters.problems(content, REPO) == []
    kinds = json.loads((REPO / "content" / "catalog" / "critters.json").read_text())
    assert set(kinds) <= {"rat", "frog", "butterfly", "crow"}
    assert critters.in_zone(content, "thimblewick")
