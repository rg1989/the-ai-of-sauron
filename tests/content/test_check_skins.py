"""A weapon's use picks its move (a spear thrusts), and a skin's turn is three numbers of degrees (docs/weapons.md)."""

from game.content.check import check
from game.content.load import load
from tests.content.conftest import edit


def problems(tree) -> list[str]:
    content_root, art_root = tree
    return check(load(content_root), art_root)


def change_catalog(tree, name, change):
    edit(tree[0] / "catalog" / f"{name}.json", change)


def test_a_spear_is_a_known_use_and_a_made_up_one_is_not(tree):
    change_catalog(tree, "items", lambda items: items["staff"].update(use="spear"))
    assert problems(tree) == []
    change_catalog(tree, "items", lambda items: items["staff"].update(use="poke"))
    found = problems(tree)
    assert len(found) == 1 and "poke" in found[0]


def test_a_skin_may_turn_its_model_by_three_numbers_of_degrees(tree):
    change_catalog(tree, "skins", lambda skins: skins["staff-wood"].update(turn=[90, 0, -90]))
    assert problems(tree) == []


def test_a_turn_that_is_not_three_numbers_is_a_problem(tree):
    change_catalog(tree, "skins", lambda skins: skins["staff-wood"].update(turn=[90, 0]))
    found = problems(tree)
    assert len(found) == 1 and "staff-wood" in found[0] and "turn" in found[0]
    change_catalog(tree, "skins", lambda skins: skins["staff-wood"].update(turn=[90, "x", 0]))
    assert len(problems(tree)) == 1
