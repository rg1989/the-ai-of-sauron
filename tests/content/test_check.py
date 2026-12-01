"""check(content, art_root) lists every promise the content cannot keep; a valid tree has none."""

import pytest

from game.content.check import check
from game.content.load import load
from tests.content.conftest import edit, write_glb, write_jpg

ACT = ("worlds", "test-world", "acts", "test-act.json")
MEADOW = ("worlds", "test-world", "zones", "meadow.json")


def problems(tree) -> list[str]:
    content_root, art_root = tree
    return check(load(content_root), art_root)


def one(tree, *words) -> str:
    """The one problem of the tree, which must hold every word."""
    found = problems(tree)
    assert len(found) == 1, found
    for word in words:
        assert word in found[0], found[0]
    return found[0]


def change_act(tree, change):
    edit(tree[0].joinpath(*ACT), change)


def nib(act) -> dict:
    return next(person for person in act["people"] if person["id"] == "nib")


def test_a_valid_tree_has_no_problems(tree):
    assert problems(tree) == []


def test_a_missing_figure_file_is_a_problem(tree):
    (tree[1] / "art" / "models" / "book.glb").unlink()
    one(tree, "book", "art/models/book.glb")


def test_a_figure_file_must_be_a_glb_or_gltf(tree):
    (tree[1] / "art" / "models" / "book.glb").write_bytes(b"not a model")
    one(tree, "book", "not a GLB")


def test_a_clip_or_bone_the_file_does_not_have_is_a_problem(tree):
    write_glb(tree[1] / "art" / "models" / "kobold.rigged.glb", ["Hip"], ["idle"])
    found = problems(tree)
    assert any("walk" in p and "clip" in p for p in found)
    assert any("R_Hand" in p for p in found)


def test_a_missing_set_part_model_is_a_problem(tree):
    (tree[1] / "art" / "kit" / "models" / "nature" / "stump.glb").unlink()
    one(tree, "stump", "nature/stump.glb")


def test_a_set_the_zone_places_must_exist(tree):
    edit(tree[0].joinpath(*MEADOW), lambda zone: zone["diorama"]["models"].append({"set": "ghost", "at": [1, 1]}))
    one(tree, "meadow", "ghost")


def test_an_unknown_kind_item_skin_or_voice_is_a_problem(tree):
    def change(act):
        nib(act)["holds"]["left"] = {"item": "cake"}
        nib(act)["holds"]["right"] = {"item": "pie", "skin": "pie-plum"}
        nib(act)["voice"] = "squeak"

    change_act(tree, change)
    found = " | ".join(problems(tree))
    assert "cake" in found and "pie-plum" in found and "squeak" in found


def test_a_voice_that_kokoro_does_not_have_is_a_problem(tree):
    edit(tree[0] / "catalog" / "voices.json", lambda voices: voices["nib"]["kokoro"].update(voice="xx_nobody"))
    one(tree, "nib", "xx_nobody")


def test_two_speakers_of_one_zone_may_not_share_a_base_voice(tree):
    edit(tree[0] / "catalog" / "voices.json", lambda voices: voices["nib"]["kokoro"].update(voice="bm_fable"))
    one(tree, "bm_fable", "meadow")


def test_an_open_exit_must_link_back(tree):
    edit(tree[0].joinpath(*MEADOW), lambda zone: zone["exits"]["D4"].update(arrive="E3"))
    found = " | ".join(problems(tree))
    assert "D4" in found and "link" in found


def test_an_exit_to_a_zone_that_is_not_built_must_be_closed(tree):
    edit(tree[0].joinpath(*MEADOW), lambda zone: zone["exits"]["H3"].pop("closed"))
    one(tree, "H3", "forest", "closed")


def test_a_person_walled_in_cannot_be_walked_up_to(tree):
    def wall_in(zone):
        zone["rows"] = ["########", "#.#....#", "###....#", "#..>...#", "#......#", "########"]

    edit(tree[0].joinpath(*MEADOW), wall_in)
    change_act(tree, lambda act: act["people"][0].update(cell="B2"))  # Folio, in the walled corner
    found = " | ".join(problems(tree))
    assert "folio" in found and "walked up to" in found


def test_a_person_must_stand_on_a_square_a_figure_can_stand_on(tree):
    change_act(tree, lambda act: nib(act).update(cell="A1"))
    assert any("nib" in p and "A1" in p for p in problems(tree))


def test_a_cutscene_speaker_must_stand_in_the_zone_where_it_plays(tree):
    change_act(tree, lambda act: act["cutscenes"][0]["lines"].append({"by": "ann", "mood": "", "text": "Hi"}))
    one(tree, "hello", "ann")


def test_a_cutscene_stage_square_must_be_walkable(tree):
    change_act(tree, lambda act: act["cutscenes"][0].update(stage=[{"who": "nib", "cell": "A1"}]))
    one(tree, "hello", "nib", "A1")


def test_a_flee_rule_must_lead_through_an_exit_of_its_zone(tree):
    change_act(tree, lambda act: nib(act)["flees"].update(exit="E3"))
    one(tree, "nib", "E3")


def test_a_persona_may_name_only_props_the_figure_shows(tree):
    change_act(tree, lambda act: nib(act).update(persona="Nib, a kobold in sunglasses with a pie in his hand."))
    found = " | ".join(problems(tree))
    assert "nib" in found and "sunglasses" in found


def test_a_text_may_not_promise_a_prop_nothing_on_the_board_shows(tree):
    change_act(tree, lambda act: act.update(opening="Morning. A pigeon sits on the stump."))
    one(tree, "opening", "pigeon")


@pytest.mark.parametrize("field", ["model", "voice"])
def test_a_ready_hero_needs_its_model_and_voice(tree, field):
    edit(tree[0] / "heroes" / "ann.json", lambda hero: hero.update({field: "nobody"}))
    one(tree, "ann", "nobody")


def test_an_object_under_a_long_set_is_walked_up_to_from_beside_the_set(tree):
    def long_stump(zone):
        zone["rows"] = ["########", "#.....##", "#......#", "#..>...#", "#......#", "########"]
        zone["diorama"]["models"] = [{"set": "stump", "at": [6.5, 2.0], "scale": 2}]  # covers G2 and G3

    edit(tree[0].joinpath(*MEADOW), long_stump)
    edit(tree[0].joinpath(*MEADOW), lambda zone: zone["objects"].update({"G2": zone["objects"].pop("F2")}))
    assert problems(tree) == []


KIT_INDEX = ("kit", "index.json")


def test_the_ground_painting_the_board_loads_must_exist(tree):
    (tree[1] / "art" / "kit" / "grounds" / "meadow-r2.jpg").unlink()
    one(tree, "meadow", "grounds/meadow-r2.jpg")


def test_an_old_painting_named_after_the_zone_does_not_count(tree):
    """LESSONS R7: the check looked for grounds/<zone>.jpg while the board loaded the file the kit index names."""
    (tree[1] / "art" / "kit" / "grounds" / "meadow-r2.jpg").unlink()
    write_jpg(tree[1] / "art" / "kit" / "grounds" / "meadow.jpg")
    one(tree, "meadow", "grounds/meadow-r2.jpg")


def test_a_zone_the_kit_index_gives_no_ground_painting_is_a_problem(tree):
    edit(tree[0].joinpath(*KIT_INDEX), lambda index: index["grounds"].pop("cave"))
    one(tree, "cave", "no ground painting")
