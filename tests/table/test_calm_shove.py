"""Shove outside a fight does what a blow outside a fight does (docs/action-panel.md section 5.5): the same targets
and refusals, the fight starts with the target's group, the hero acts first and the shove is its action. A refused
shove changes nothing, a fight it would have started included. Dash, Dodge, Disengage and Help stay refused outside a
fight."""

import copy
import random

import pytest

from game.rules import shove
from game.table.errors import Refused as TableRefused
from game.table.identity import Player
from game.table.refusal import Refused
from tests.table.real_world import kinds_of, real_game, real_stage
from tests.table.tables import HOST, Echo, close, make_table

P2 = Player("p2", "")


def calm(heroes=None):
    return real_stage(random.Random(5), heroes or {"roman": "L23", "nina": "B2"})


def test_a_shove_outside_a_fight_starts_it_with_the_hero_first():
    stage = calm()
    result = stage.move("roman", "shove", "nib")
    battle = stage.game.fight
    assert battle is not None and battle.order[0] == "roman" and battle.current == "roman"
    assert battle.action_used is True and "nib" in battle.order
    kinds = kinds_of(stage.take())
    assert kinds[0] == "turn" and kinds[1:3] == ["roll", "attack"]
    assert result["move"] == "shove" and result["fact"]


def refused_quietly(stage, words: str, target: str = "nib") -> None:
    """The shove is refused with these words and changes nothing: no fight, no event, no die rolled."""
    before, dice = copy.deepcopy(stage.game), stage.rng.getstate()
    with pytest.raises(Refused, match=words):
        stage.move("roman", "shove", target)
    assert stage.game == before
    assert stage.events == []
    assert stage.rng.getstate() == dice  # no initiative rolled for a fight that never opens


def test_a_refused_shove_outside_a_fight_changes_nothing():
    stage = calm({"roman": "B2", "nina": "J23"})
    refused_quietly(stage, "Nib is not beside Roman.")
    assert stage.game.fight is None


def test_a_shove_at_one_too_big_outside_a_fight_is_refused_before_the_fight(monkeypatch):
    monkeypatch.setattr(shove, "too_big", lambda content, target: target.id == "nib")
    refused_quietly(calm({"roman": "L23", "nina": "B2"}), "Nib is too big to shove.")


def test_a_shove_with_no_foe_or_by_a_hero_who_is_down_has_the_fight_words():
    stage = calm({"roman": "L23", "nina": "B2"})
    refused_quietly(stage, "Roman needs a foe beside them for Shove.", target="roman")
    stage.game.figures["roman"].down = True
    refused_quietly(stage, "Roman cannot move now.")


def test_a_shove_on_the_party_or_a_down_figure_is_refused_as_a_blow_is():
    stage = calm({"roman": "L23", "nina": "L22"})
    with pytest.raises(Refused, match="Nina is on Roman's side."):
        stage.move("roman", "shove", "nina")
    stage.game.figures["nib"].down = True
    with pytest.raises(Refused, match="Nib is already down."):
        stage.move("roman", "shove", "nib")
    assert stage.game.fight is None and stage.take() == []


def test_the_other_moves_stay_refused_outside_a_fight():
    stage = calm()
    for move in ("dash", "dodge", "disengage", "help"):
        with pytest.raises(Refused, match="Only in a fight."):
            stage.move("roman", move, "nib" if move == "help" else "roman")
    assert stage.game.fight is None


def test_a_sneaking_heros_shove_surprises_nobody_and_gives_no_unseen_edge():
    """A shove makes no attack roll: the opening's Unseen rule gives nothing (as for a save spell)."""
    stage = calm({"roman": "K24", "nina": "B2"})  # behind Nib, the watch has not noticed the party
    stage.game.figures["roman"].sneaking = True
    stage.move("roman", "shove", "nib")
    turn = stage.take()[0]
    assert turn["cue"] == "turn" and not turn.get("notes")
    assert stage.game.fight.unseen == {}


def test_a_shove_that_opens_a_rematch_says_so():
    stage = calm()
    stage.game.bested_by = ["nib"]
    assert stage.move("roman", "shove", "nib")["rematch"] is True


@pytest.fixture
def table(tmp_path):
    made = make_table(tmp_path, brain=Echo())
    made.game = real_game({"roman": "L23", "nina": "B2"})
    made.game.difficulty = "standard"
    for player in (HOST, P2):
        made.subscribe(player)
    yield made
    close(made)


def test_a_shove_through_the_attack_command_starts_the_fight_and_is_told(table):
    table.command(HOST, "attack", {"seat": 1, "target": "nib", "attack": "shove"})
    assert table.idle(10)
    assert table.game.fight is not None
    assert any("shove" in user.lower() for _, user in table.brain.calls)


def test_a_dodge_through_the_attack_command_outside_a_fight_is_409(table):
    with pytest.raises(TableRefused) as refused:
        table.command(HOST, "attack", {"seat": 1, "target": "roman", "attack": "dodge"})
    assert refused.value.status == 409 and refused.value.reason == "Only in a fight."
