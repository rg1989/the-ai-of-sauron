"""A kind belongs to worlds (package G1, rule 3): a kind of content/catalog/kinds.json may say `"worlds": [...]`;
without it the kind belongs to every world. A campaign's content holds only the kinds of its world, so the DM is
offered, `spawn` accepts and the act's checks know only those (game/content/load.py); the check refuses a `worlds`
that names no world, and a person of the act whose kind belongs to another world (game/content/check_kinds.py)."""

from game.content import check_kinds
from game.content.load import load
from tests.content.conftest import edit, write_json
from tests.content.test_check import change_act, nib, one, problems

KINDS = ("catalog", "kinds.json")


def kind_worlds(tree, worlds) -> None:
    edit(tree[0].joinpath(*KINDS), lambda kinds: kinds["kobold"].update(worlds=worlds))


def other_world(tree) -> None:
    write_json(tree[0] / "worlds" / "wild-world" / "world.json", {"id": "wild-world", "name": "Other", "acts": []})


def another_kind(tree, worlds) -> None:
    def change(kinds):
        kinds["ghoul"] = {**kinds["kobold"], "name": "ghoul", "worlds": worlds}

    edit(tree[0].joinpath(*KINDS), change)


def test_a_kind_without_worlds_belongs_to_every_world(tree):
    assert "kobold" in load(tree[0]).kinds
    assert problems(tree) == []


def test_a_kind_of_this_world_is_in_the_campaign(tree):
    kind_worlds(tree, ["test-world"])
    assert "kobold" in load(tree[0]).kinds
    assert problems(tree) == []


def test_a_kind_of_another_world_is_not_in_the_campaign(tree):
    other_world(tree)
    another_kind(tree, ["wild-world"])
    assert "ghoul" not in load(tree[0]).kinds
    assert check_kinds.problems(load(tree[0])) == []


def test_a_worlds_that_names_no_world_is_a_problem(tree):
    another_kind(tree, ["no-such-world"])
    one(tree, "kind ghoul", "no-such-world", "no world")


def test_worlds_is_a_list_of_world_ids(tree):
    kind_worlds(tree, "test-world")
    found = check_kinds.problems(load(tree[0]))
    assert found == ["kind kobold: worlds is a list of world ids (folders of content/worlds/), not 'test-world'"]


def test_a_person_of_a_kind_of_another_world_is_a_problem(tree):
    other_world(tree)
    another_kind(tree, ["wild-world"])
    change_act(tree, lambda act: nib(act).update(kind="ghoul"))
    found = check_kinds.problems(load(tree[0]))
    assert found == ["nib: kind ghoul belongs to the worlds wild-world, not to test-world"]


def test_a_quest_cannot_wait_for_a_kind_of_another_world(tree):
    other_world(tree)
    another_kind(tree, ["wild-world"])
    edit(tree[0].joinpath(*KINDS), lambda kinds: kinds["ghoul"].update(spawnable=True))
    change_act(tree, lambda act: act["quests"][0].update(done={"gone": ["ghoul"]}))
    one(tree, "quest pies", "ghoul", "nor a kind it can spawn")
