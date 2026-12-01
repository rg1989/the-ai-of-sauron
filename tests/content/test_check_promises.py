"""The content check keeps promises per place: a text names only what its own zone shows, a cutscene names real
people on free squares, no chest promises loot, no object hands out a thing, and worn gear the model draws is in
its looks (review findings 3 to 7)."""

import pytest

from tests.content.conftest import edit
from tests.content.test_check import MEADOW, change_act, nib, one, problems

CAVE = ("worlds", "test-world", "zones", "cave.json")


def scene(act) -> dict:
    return act["cutscenes"][0]


def add_cave_scene(act, text: str) -> None:
    act["cutscenes"].append(
        {
            "id": "below",
            "title": "Below",
            "when": {"enter": "cave"},
            "backdrop": "art/cutscenes/hello.jpg",
            "lines": [{"by": "folio", "mood": "", "text": text}],
        }
    )


def test_hero_gear_and_unplaced_figures_do_not_make_a_prop_shown(tree):
    edit(tree[0] / "heroes" / "ann.json", lambda hero: hero.update(looks="a tall woman with a sword"))
    edit(tree[0] / "catalog" / "figures.json", lambda figures: figures["ann"].update(looks="a woman with a sword"))
    change_act(tree, lambda act: scene(act)["lines"].append({"by": "folio", "mood": "", "text": "A sword!"}))
    one(tree, "hello", "sword")


def test_a_zone_text_names_only_props_shown_in_that_zone(tree):
    edit(tree[0].joinpath(*CAVE), lambda zone: zone["objects"].update({"E3": {"name": "A pie", "uses": ["Eat"]}}))
    one(tree, "cave", "pie")


def test_a_cutscene_names_only_props_shown_where_it_plays(tree):
    change_act(tree, lambda act: add_cave_scene(act, "Nib dropped a pie down here."))
    one(tree, "below", "pie")
    change_act(tree, lambda act: scene(act)["lines"].append({"by": "folio", "mood": "", "text": "A pie!"}))
    assert not any("hello" in problem for problem in problems(tree))


@pytest.mark.parametrize("words", ["a glitter bomb", "an old trunk", "a lucky rock", "a spoon", "a mop"])
def test_items_the_story_used_to_promise_are_prop_words(tree, words):
    change_act(tree, lambda act: act.update(opening=f"Morning. There is {words} on the grass."))
    one(tree, "opening")


def test_a_walk_after_a_cutscene_must_name_a_person_of_the_zone(tree):
    change_act(tree, lambda act: scene(act).update(after=[{"who": "ghost", "walk": "E3"}]))
    one(tree, "hello", "ghost")


def test_two_stage_figures_may_not_share_a_square(tree):
    change_act(
        tree, lambda act: scene(act).update(stage=[{"who": "nib", "cell": "E3"}, {"who": "folio", "cell": "E3"}])
    )
    one(tree, "hello", "E3", "share")


def test_a_stage_square_may_not_be_where_someone_else_stands(tree):
    change_act(tree, lambda act: scene(act).update(stage=[{"who": "folio", "cell": "C2"}]))
    one(tree, "hello", "C2", "nib")


def test_a_chest_tile_is_a_problem_since_nothing_can_be_found_in_one(tree):
    def chest(zone):
        zone["legend"]["$"] = "chest"
        zone["rows"][4] = "#....$.#"

    edit(tree[0].joinpath(*MEADOW), chest)
    one(tree, "meadow", "chest", "F5")


@pytest.mark.parametrize("use", ["Take one", "Borrow it for a while", "Pry off a crystal", "Grab one"])
def test_an_object_use_may_not_hand_out_a_thing(tree, use):
    edit(tree[0].joinpath(*MEADOW), lambda zone: zone["objects"]["F2"]["uses"].append(use))
    one(tree, "meadow", use)


def armoured(tree, looks: str) -> None:
    def catalogue(items):
        items["leather-armor"] = {
            "name": "leather armor",
            "words": ["leather armor"],
            "slot": "body",
            "use": "armor",
            "skin": "on-model",
            "shows": ["leather"],
            "stats": {"ac": 11},
        }

    edit(tree[0] / "catalog" / "items.json", catalogue)
    edit(tree[0] / "catalog" / "skins.json", lambda skins: skins.update({"on-model": {"build": "none"}}))
    edit(tree[0] / "catalog" / "figures.json", lambda figures: figures["ann"].update(looks=looks))

    def wear(hero):
        hero.update(wears={"body": {"item": "leather-armor"}}, armor="leather-armor", looks=looks)

    edit(tree[0] / "heroes" / "ann.json", wear)


def test_worn_gear_the_model_must_draw_has_to_be_in_its_looks(tree):
    armoured(tree, "a tall woman in a long green gown")
    one(tree, "ann", "leather armor", "looks")


def test_worn_gear_the_looks_shows_is_fine(tree):
    armoured(tree, "a tall woman in a leather jerkin")
    assert problems(tree) == []


def test_a_hero_armor_must_be_an_armor_item(tree):
    edit(tree[0] / "heroes" / "ann.json", lambda hero: hero.update(armor="staff"))
    one(tree, "ann", "armor", "staff")


def test_a_person_with_an_on_model_item_in_hand_is_checked_too(tree):
    armoured(tree, "a tall woman in a leather jerkin")
    change_act(tree, lambda act: nib(act).update(wears={"body": {"item": "leather-armor"}}))
    one(tree, "nib", "leather armor")
