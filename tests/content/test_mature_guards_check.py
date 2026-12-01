"""The check of a romance's `guards` (game/content/check_mature.py; docs/notes/last-look.md piece 7): a list of the
act's people, never the person itself; left out, nothing is asked."""

from tests.content.test_check import change_act
from tests.content.test_mature_check import folio, found, mature, romance


def test_guards_name_people_of_the_act(tree):
    mature(tree)
    assert found(tree) == []
    change_act(tree, lambda act: folio(act).update(romance=romance(guards=["nib"])))
    assert found(tree) == []
    change_act(tree, lambda act: folio(act).update(romance=romance(guards=["nib", "ghost", "folio"])))
    assert found(tree) == [
        "folio: romance guards names ghost, who is not a person of the act",
        "folio: romance guards names folio itself",
    ]
    change_act(tree, lambda act: folio(act).update(romance=romance(guards="nib")))
    assert found(tree) == ["folio: romance guards is a list of person ids, not 'nib'"]
