"""A person nobody can attack (package G1, rule 1), on the real Dappled Downs with Maple made `spared` in the test:
a blow, a spell, a shove and a steal at her are refused with the act's sentence and change nothing (no fight, no die
rolled); the DM cannot start a fight with her, and a fight started with others leaves her out; her side stays
neutral. Without `spared` (the default) a blow at a neutral person opens a fight as today."""

import copy
import random
from dataclasses import replace

import pytest

from game.dm.acts import apply
from game.dm.acts.base import Ctx
from game.dm.board_text import board_text
from game.table.refusal import Refused
from tests.table.act_rules import act_content, stage_of
from tests.table.real_world import real_content

LINE = "Maple only laughs, and your hand will not close on her."
BESIDE = {"roman": "W24", "nina": "V24"}  # Maple stands at X24


def spared_content(line: str = LINE):
    people = dict(real_content().act.people)
    people["maple"] = replace(people["maple"], spared=line)
    return act_content(people=people)


def stage(rng=None):
    return stage_of(spared_content(), rng or random.Random(3), BESIDE)


def refused(stage, do) -> None:
    """Refused with the act's sentence, and nothing changed: no event, no fight."""
    before = copy.deepcopy(stage.game)
    with pytest.raises(Refused) as caught:
        do(stage)
    assert str(caught.value) == LINE
    assert stage.game == before and stage.events == []


def test_a_blow_at_a_spared_person_is_refused_with_the_acts_sentence():
    refused(stage(), lambda s: s.attack("roman", "maple", "quarterstaff"))


def test_a_spell_at_a_spared_person_is_refused_with_the_acts_sentence():
    refused(stage(), lambda s: s.attack("roman", "maple", "fire-bolt"))


def test_a_shove_at_a_spared_person_is_refused_with_the_acts_sentence():
    refused(stage(), lambda s: s.move("roman", "shove", "maple"))


def test_a_steal_from_a_spared_person_is_refused_with_the_acts_sentence():
    refused(stage(), lambda s: s.steal("roman", "maple", None))


def test_a_spared_person_keeps_the_side_the_story_gives():
    s = stage()
    with pytest.raises(Refused):
        s.attack("roman", "maple", "quarterstaff")
    assert s.game.figures["maple"].side == "neutral"


def test_the_dm_cannot_start_a_fight_with_a_spared_person():
    s = stage()
    with pytest.raises(Refused, match="Maple Crumbsworth cannot be harmed: " + LINE):
        apply(s, "fight", {"with": ["maple"]}, Ctx(hero="roman", said="We fight!"))
    assert s.game.fight is None


def test_a_fight_started_with_others_leaves_a_spared_person_out():
    s = stage()
    s.start_fight(["nib", "maple"])
    assert "maple" not in s.game.fight.order and "nib" in s.game.fight.order
    assert s.game.figures["maple"].side == "neutral"


def test_the_dm_is_told_a_spared_person_cannot_be_harmed():
    s = stage()
    row = next(line for line in board_text(s.game, s.content).splitlines() if line.startswith("- maple |"))
    assert row.endswith(f"| cannot be harmed: {LINE}")


def test_without_spared_a_blow_at_a_neutral_person_opens_a_fight_as_today():
    s = stage_of(act_content(), random.Random(3), BESIDE)
    s.attack("roman", "maple", "quarterstaff")
    assert s.game.fight is not None and "maple" in s.game.fight.order
    row = next(line for line in board_text(s.game, s.content).splitlines() if line.startswith("- maple |"))
    assert "cannot be harmed" not in row
