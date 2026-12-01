"""The Invitation's slice with the three rules of package G1, on the real content: Lord Aurel Varga is neutral and
spared (a blow is refused with the act's sentence), the church door is kept by Father Emeric (his word opens it,
and "The locked church" is done then), and the risen dead may be spawned (tests/table/test_kind_worlds_play.py)."""

import copy

import pytest

from game.dm.acts import apply
from game.dm.acts.base import Ctx
from game.rules import quests
from game.rules.grid import parse_cell
from game.table.refusal import Refused
from tests.table.test_kind_worlds_play import karnholt_stage

SPARED = "He does not move, and your blow finds only cold air. He smiles as if you had bowed."


def test_the_lord_is_neutral_and_cannot_be_struck():
    s = karnholt_stage()
    s.game.figures["roman"].cell = parse_cell("X4")  # beside the lord at X3
    before = copy.deepcopy(s.game)
    with pytest.raises(Refused) as caught:
        s.attack("roman", "lord", "quarterstaff")
    assert str(caught.value) == SPARED
    assert s.game == before and s.game.figures["lord"].side == "neutral"


def test_the_church_door_opens_on_father_emerics_word():
    s = karnholt_stage()
    s.game.quests["locked-church"] = "open"
    s.game.figures["roman"].cell = parse_cell("AH12")  # at the church porch; Emeric stands at AJ11
    ctx = Ctx(hero="roman", said="Father, open your church to us.")
    s.game.figures["emeric"].cell = parse_cell("AH20")
    with pytest.raises(Refused, match="Nobody here can open the church door: Father Emeric keeps it"):
        apply(s, "unlock", {"door": "the church door"}, ctx)
    s.game.figures["emeric"].cell = parse_cell("AJ11")
    apply(s, "unlock", {"door": "the church door"}, ctx)
    assert s.game.doors_unlocked == ["karnholt:AH10"]
    assert quests.finish(s.game, s.content) == ["locked-church"]
