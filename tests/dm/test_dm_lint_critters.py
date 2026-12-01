"""Critters and the narration lint (docs/decisions.md section 7): a critter kind the party's zone lists counts as
shown, so "a rat scurries past the barrels" is allowed there; in a zone that does not list it, it is still refused."""

import dataclasses
import json

from game.dm.lint import lint
from game.dm.reply import Say
from tests.dm.fixtures import CONTENT, has, make_game


def content_with(tmp_path, zone: str, kinds: dict):
    """The fixture's content, its root a folder where `zone`'s file lists these critters."""
    path = tmp_path / "worlds" / "dappled-downs" / "zones" / f"{zone}.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"id": zone, "critters": kinds}))
    return dataclasses.replace(CONTENT, root=str(tmp_path))


def narrate(text, content):
    return lint(Say("narrator", text), make_game(), content)


def test_a_rat_in_a_zone_that_lists_rats_is_fine(tmp_path):
    content = content_with(tmp_path, "thimblewick", {"rat": 4})
    assert narrate("A rat scurries along the wall.", content) == []
    assert narrate("Two rats squeak behind the barrels.", content) == []


def test_a_rat_in_a_zone_that_lists_none_is_refused(tmp_path):
    content = content_with(tmp_path, "underburrow", {"rat": 4})
    assert has(narrate("A rat scurries along the wall.", content), "No rat is on the BOARD")


def test_a_kind_the_zone_does_not_list_is_still_refused(tmp_path):
    content = content_with(tmp_path, "thimblewick", {"rat": 4})
    assert has(narrate("A crow caws from the roof.", content), "No crow is on the BOARD")
