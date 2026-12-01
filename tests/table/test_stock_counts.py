"""A thing in stock is handed out once (final play of The Invitation: Dorka handed Nina a second hand mirror). A
person's stock entry `{"item": "hand-mirror", "count": 1}` is that many in all; a plain id is as many as the story
wants (Maple's pies, as today). The DM's board says what is left of a counted stock; a give from it is refused when
none is left (game/rules/stock.py). Real content: Maple (her stock: a gooseberry pie) at X24 in Thimblewick."""

from dataclasses import asdict, replace
from pathlib import Path

import pytest

from game.content.load import load
from game.dm.board_text import board_text
from game.state.store import game_from
from game.table import stage_steal
from game.table.refusal import Refused
from game.table.stagehand import Stagehand
from tests.table.real_world import ROOT, real_content, real_game, real_stage

BY_MAPLE = {"roman": "X23", "nina": "W23"}


def counted_stage(count: int = 1) -> Stagehand:
    content = real_content()
    maple = replace(content.act.people["maple"], stock_counts={"gooseberry-pie": count})
    act = replace(content.act, people={**content.act.people, "maple": maple})
    return Stagehand(real_game(BY_MAPLE), replace(content, act=act))


def test_a_plain_stock_hands_out_as_many_as_wanted():
    stage = real_stage(heroes=BY_MAPLE)
    for _ in range(3):
        stage.give("gooseberry-pie", "maple", "roman")
    assert stage.game.handed == {}


def test_a_counted_stock_hands_out_its_count_then_refuses():
    stage = counted_stage(1)
    stage.give("gooseberry-pie", "maple", "roman")
    with pytest.raises(Refused, match="Maple Crumbsworth has no gooseberry-pie left to give"):
        stage.give("gooseberry-pie", "maple", "nina")
    assert stage.game.handed == {"maple:gooseberry-pie": 1}
    two = counted_stage(2)
    two.give("gooseberry-pie", "maple", "roman")
    two.give("gooseberry-pie", "maple", "nina")


def test_what_was_handed_out_is_saved():
    stage = counted_stage(1)
    stage.give("gooseberry-pie", "maple", "roman")
    assert game_from(asdict(stage.game)).handed == {"maple:gooseberry-pie": 1}


def test_the_board_says_what_is_left_of_a_counted_stock_only():
    stage = counted_stage(1)
    assert "hands out gooseberry-pie (1 left)" in board_text(stage.game, stage.content)
    stage.give("gooseberry-pie", "maple", "roman")
    assert "hands out gooseberry-pie (none left)" in board_text(stage.game, stage.content)
    plain = real_stage(heroes=BY_MAPLE)
    assert "hands out" not in board_text(plain.game, plain.content)  # the first campaign's board as it was


def test_nothing_is_stolen_from_a_stock_with_none_left():
    stage = counted_stage(1)
    maple = stage.game.figures["maple"]
    assert "gooseberry-pie" in stage_steal.takeable(stage, maple)
    stage.give("gooseberry-pie", "maple", "roman")
    assert "gooseberry-pie" not in stage_steal.takeable(stage, maple)


def test_the_invitation_hands_out_each_hunter_s_tool_once():
    content = load(ROOT, "karnholt-vale", "the-invitation")
    people = content.act.people
    assert people["dorka"].stock_counts == {"hand-mirror": 1}
    assert people["emeric"].stock_counts == {"holy-water": 3}
    assert people["marta"].stock_counts == {"ash-stake": 1}
    assert "crypt-key" not in [item for p in people.values() for item in p.stock]  # Pell holds it: one key


def test_a_bad_stock_entry_is_a_content_error(tmp_path: Path):
    from game.content.load import build_stock

    assert build_stock({"stock": ["pie", {"item": "mirror", "count": 2}]}) == {"pie": None, "mirror": 2}
    with pytest.raises(ValueError, match="a stock entry is an item id or"):
        build_stock({"stock": [{"item": "mirror", "count": 0}]})
