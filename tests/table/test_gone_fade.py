"""How a creature that leaves by a bargain is shown (docs/notes/last-look.md piece 6): a person's `gone` may say
`"cue": "fade"` (a plain fade, no light: one who walks off or is let go) or `"cue": "rested"` (the default: the pale
light of the laid to rest) for the act's rested way. A slain creature falls as before."""

from game.content import check_gone
from game.content.load import load
from game.rules import defeat
from tests.rules.boards import Dice
from tests.table.act_rules import slay_content, stage_of
from tests.table.real_world import ROOT, kinds_of
from tests.table.test_defeat_stage import KILLING_BLOW
from tests.table.test_gone_words import OWN, own_content


def test_a_creature_let_go_fades_without_the_pale_light():
    stage = stage_of(own_content({**OWN, "cue": "fade"}))
    stage.catch("nib", "befriend")
    assert kinds_of(stage.take())[-1] == "fade"
    assert stage.game.figures["nib"].status == "rested"


def test_without_a_cue_and_with_rested_the_pale_light_shows():
    for gone in (OWN, {**OWN, "cue": "rested"}):
        stage = stage_of(own_content(gone))
        stage.catch("nib", "trick")
        assert kinds_of(stage.take())[-1] == "rested"
    plain = stage_of(slay_content())
    plain.catch("nib", "trick")
    assert kinds_of(plain.take())[-1] == "rested"


def test_a_slain_creature_still_falls():
    stage = stage_of(own_content({**OWN, "cue": "fade"}), Dice(*KILLING_BLOW))
    stage.attack("roman", "nib", "quarterstaff")
    assert "slain" in kinds_of(stage.take())


def test_the_cue_is_a_word_the_board_knows():
    assert check_gone.problems(own_content({**OWN, "cue": "fade"})) == []
    assert check_gone.problems(own_content({"cue": "fade"})) == []
    assert check_gone.problems(own_content({**OWN, "cue": "sparkle"})) == [
        "nib: gone's cue is how its rested end is shown (rested, fade), not 'sparkle'"
    ]
    assert defeat.end_cue("rested", {"cue": "fade"}) == "fade"
    assert defeat.end_cue("slain", {"cue": "fade"}) == "slain"
    assert defeat.end_cue("caught", {}) == "burst"


def test_lady_sabine_fades_when_she_leaves():
    content = load(ROOT, act="the-invitation")
    assert content.act.people["sabine"].gone.get("cue") == "fade"
    assert check_gone.problems(content) == []
