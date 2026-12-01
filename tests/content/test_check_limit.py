"""The check of a romance's limit (game/content/check_limit.py)."""

from dataclasses import replace

from game.content import check_limit
from tests.table.mature_act import MAPLE, mature_content


def with_maple(romance):
    content = mature_content()
    people = {**content.act.people, "maple": replace(content.act.people["maple"], romance=romance)}
    return replace(content, act=replace(content.act, people=people))


def test_a_limit_is_warm_or_close_or_left_out():
    assert check_limit.problems(mature_content()) == []
    assert check_limit.problems(with_maple({**MAPLE, "limit": "close"})) == []
    assert check_limit.problems(with_maple({**MAPLE, "limit": "lover"})) == [
        "maple: romance limit is warm or close (as far as the bond goes), not 'lover'"
    ]
