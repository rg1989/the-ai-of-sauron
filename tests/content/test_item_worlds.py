"""An item belongs to worlds, as a kind does (docs/notes/loose-ends.md, piece 1): an item of
content/catalog/items.json may say `"worlds": [...]`; without it the item belongs to every world (the heroes' weapons
and gear are shared: the same heroes play every campaign). A campaign's content holds only its world's items, so the
DM is offered and every rule reads only those (game/content/load.py); the check refuses a `worlds` that names no
world, and a person of the act (or a ready hero) who holds, wears or stocks an item of another world
(game/content/check_item_worlds.py)."""

from game.content import check_item_worlds
from game.content.load import load
from game.dm.prompt import system_prompt
from tests.content.conftest import edit, write_json
from tests.content.test_check import change_act, nib, problems
from tests.table.real_world import ROOT, real_content

ITEMS = ("catalog", "items.json")


def item_worlds(tree, key, worlds) -> None:
    edit(tree[0].joinpath(*ITEMS), lambda items: items[key].update(worlds=worlds))


def other_world(tree) -> None:
    write_json(tree[0] / "worlds" / "wild-world" / "world.json", {"id": "wild-world", "name": "Other", "acts": []})


def another_item(tree, worlds) -> None:
    def change(items):
        items["stake"] = {**items["pie"], "name": "stake", "words": ["stake"], "worlds": worlds}

    edit(tree[0].joinpath(*ITEMS), change)


def test_an_item_without_worlds_belongs_to_every_world(tree):
    assert {"pie", "staff"} <= set(load(tree[0]).items)
    assert problems(tree) == []


def test_an_item_of_this_world_is_in_the_campaign(tree):
    item_worlds(tree, "pie", ["test-world"])
    assert "pie" in load(tree[0]).items
    assert problems(tree) == []


def test_an_item_of_another_world_is_not_in_the_campaign(tree):
    other_world(tree)
    another_item(tree, ["wild-world"])
    assert "stake" not in load(tree[0]).items
    assert check_item_worlds.problems(load(tree[0])) == []
    assert problems(tree) == []


def test_an_item_of_both_worlds_is_in_the_campaign(tree):
    other_world(tree)
    another_item(tree, ["wild-world", "test-world"])
    assert "stake" in load(tree[0]).items


def test_a_worlds_that_names_no_world_is_a_problem(tree):
    another_item(tree, ["no-such-world"])
    found = check_item_worlds.problems(load(tree[0]))
    assert found == ["item stake: worlds names no-such-world, which is no world of content/worlds/"]


def test_worlds_is_a_list_of_world_ids(tree):
    item_worlds(tree, "pie", "test-world")
    found = check_item_worlds.problems(load(tree[0]))
    assert found == ["item pie: worlds is a list of world ids (folders of content/worlds/), not 'test-world'"]


def test_an_empty_worlds_is_a_problem(tree):
    item_worlds(tree, "pie", [])
    found = check_item_worlds.problems(load(tree[0]))
    assert found == [
        "item pie: worlds is a list of world ids (folders of content/worlds/), not []",
        "nib: holds right pie, an item of no world, not of test-world",
    ]


def test_a_person_who_holds_an_item_of_another_world_is_a_problem(tree):
    other_world(tree)
    item_worlds(tree, "pie", ["wild-world"])
    found = check_item_worlds.problems(load(tree[0]))
    assert found == ["nib: holds right pie, an item of the worlds wild-world, not of test-world"]


def test_a_person_who_wears_an_item_of_another_world_is_a_problem(tree):
    other_world(tree)
    another_item(tree, ["wild-world"])
    change_act(tree, lambda act: nib(act).update(holds={}, wears={"neck": {"item": "stake"}}))
    found = check_item_worlds.problems(load(tree[0]))
    assert found == ["nib: wears neck stake, an item of the worlds wild-world, not of test-world"]


def test_a_person_who_stocks_an_item_of_another_world_is_a_problem(tree):
    other_world(tree)
    another_item(tree, ["wild-world"])
    change_act(tree, lambda act: nib(act).update(stock=["stake"]))
    found = check_item_worlds.problems(load(tree[0]))
    assert found == ["nib: stocks stake, an item of the worlds wild-world, not of test-world"]


def test_a_ready_hero_who_carries_an_item_of_another_world_is_a_problem(tree):
    other_world(tree)
    item_worlds(tree, "staff", ["wild-world"])
    found = check_item_worlds.problems(load(tree[0]))
    assert "hero ann: holds right staff, an item of the worlds wild-world, not of test-world" in found
    assert "hero ann: carries staff, an item of the worlds wild-world, not of test-world" in found


def test_the_whole_check_names_an_item_of_another_world(tree):
    other_world(tree)
    item_worlds(tree, "pie", ["wild-world"])
    assert "nib: holds right pie, an item of the worlds wild-world, not of test-world" in problems(tree)


FIRST_STORY = {"pie", "gooseberry-pie", "shiny-button", "bottle-cap-crown", "lift-crank"}
GOTHIC = {"ash-stake", "holy-water", "hand-mirror", "crypt-key"}
SHARED = {"quarterstaff", "dagger", "longsword", "shortbow", "arrow", "leather-armor", "chain-mail", "shield"}


def test_on_the_real_content_each_story_has_its_own_things_and_the_heroes_gear_is_shared():
    downs, vale = real_content(), load(ROOT, act="the-invitation")
    assert FIRST_STORY | SHARED <= set(downs.items) and not GOTHIC & set(downs.items)
    assert GOTHIC | SHARED <= set(vale.items) and not FIRST_STORY & set(vale.items)
    assert check_item_worlds.problems(downs) == [] and check_item_worlds.problems(vale) == []


def test_the_first_campaigns_dm_is_offered_none_of_the_gothic_things():
    offered = next(line for line in system_prompt(real_content()).splitlines() if line.startswith("Items you may"))
    assert "pie" in offered and not any(item in offered for item in GOTHIC)
