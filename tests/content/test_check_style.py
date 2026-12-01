"""An act's `style` (game/content/check_style.py): the DM sliders it starts at, each a known slider at a step 0..4
(adult past 2 only in an act rated for adults)."""

from dataclasses import replace

from game.content import check_style
from tests.table.mature_act import mature_content
from tests.table.real_world import real_content


def with_style(value, content=None):
    content = content or real_content()
    return replace(content, act=replace(content.act, style=value))


def test_the_real_acts_and_no_style_pass():
    assert check_style.problems(real_content()) == []
    assert check_style.problems(with_style(None)) == []


def test_an_unknown_slider_a_bad_step_or_adult_past_romance_is_named():
    found = check_style.problems(with_style({"spice": 2, "gore": 7, "adult": 3}))
    assert any("spice" in p for p in found)
    assert any("gore" in p and "0 to 4" in p for p in found)
    assert any("adult" in p and "0 to 2" in p for p in found)
    assert check_style.problems(with_style({"adult": 4}, mature_content())) == []
    assert check_style.problems(with_style("grim"))
