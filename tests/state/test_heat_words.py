"""The server's own words for the scenes levels say what the DM is told (docs/notes/loose-ends.md, piece 3): at
Explicit a scene of sex is played openly and at length, never "may be"; at Veiled it is one line, then it cuts
away. The lobby's agreement and the levels' about lines are those words (game/state/romance.py HEATS,
game/content/mature.py AGREEMENT); the DM's are game/dm/prompt_mature.py."""

from game.content.mature import AGREEMENT
from game.state.romance import HEATS

ABOUT = {heat.id: heat.about for heat in HEATS}


def test_explicit_says_the_scene_is_played_openly_and_at_length():
    assert "may" not in ABOUT["explicit"]
    assert "openly and at length" in ABOUT["explicit"] and "never cuts away" in ABOUT["explicit"]


def test_veiled_is_one_line_then_it_cuts_away():
    assert "one line, then it cuts away" in ABOUT["veiled"]


def test_the_agreement_says_both_as_the_dm_is_told():
    assert "may be played" not in AGREEMENT
    assert "Explicit (it is played openly and at length" in AGREEMENT
    assert "Veiled (a scene of sex is one line, then it cuts away)" in AGREEMENT
