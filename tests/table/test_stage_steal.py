"""Steal is a rule in code (docs/action-panel.md section 5.2): a hero lifts one thing off a figure that is no hero,
outside a fight, with a Dexterity (Sleight of Hand) check against its passive Perception (15 for a figure with no
such number). The order: its pack, its stock, a thing in its hand that is no weapon and no shield. A success moves
exactly one thing into the hero's pack with the give cue; a failure moves nothing. A refusal rolls no die.
Real content: Maple (her stock: a gooseberry pie) at X24 in Thimblewick; Nib holds two pies."""

import copy

import pytest

from game.state.model import Fight, Held
from game.table import stage_steal
from game.table.refusal import Refused
from game.table.stagehand import Stagehand
from tests.rules.boards import Dice
from tests.table.real_world import kinds_of, real_stage

BESIDE_MAPLE = {"roman": "W24", "nina": "B2"}


def stage_with(*rolls, heroes=None):
    return real_stage(Dice(*rolls), heroes or BESIDE_MAPLE)


def refused(stage, words: str, target: str = "maple", item=None) -> None:
    """Refused with these words, and nothing changed: no event, no die rolled (Dice fails loudly when used)."""
    before = copy.deepcopy(stage.game)
    with pytest.raises(Refused, match=words):
        stage.steal("roman", target, item)
    assert stage.game == before and stage.events == []


def test_a_success_puts_maples_pie_in_romans_pack_with_the_give_cue():
    stage = stage_with(20)
    out = stage.steal("roman", "maple")
    roman = stage.game.figures["roman"]
    assert out["ok"] is True and out["item"] == "gooseberry-pie"
    assert roman.pack[-1] == Held("gooseberry-pie") and "left" not in roman.holds  # the pack, not the free hand
    events = stage.take()
    assert kinds_of(events) == ["roll", "give"]
    assert events[1] == {**events[1], "who": "maple", "to": "roman", "item": "gooseberry-pie"}
    assert (
        out["fact"] == "Roman steals the gooseberry pie from Maple Crumbsworth, unnoticed: it is in Roman's pack now."
    )


def test_the_roll_is_sleight_of_hand_against_fifteen_for_a_figure_with_no_perception():
    stage = stage_with(14)  # 14 + 1 = 15: just enough
    out = stage.steal("roman", "maple")
    roll = stage.take()[0]
    assert roll["label"].startswith("Roman: sleight of hand") and roll["against"] == "DC 15"
    assert out["ok"] is True and out["result"] == "Roman sleight of hand 15 vs DC 15: success."


def test_a_figure_with_a_perception_number_sets_its_own_dc():
    stage = stage_with(12)
    stage.game.figures["maple"].checks = {"perception": 4}
    out = stage.steal("roman", "maple")
    assert stage.take()[0]["against"] == "DC 14" and out["ok"] is False
    assert stage_steal.passive(stage.game.figures["maple"]) == 14
    maple = stage.game.figures["maple"]
    maple.checks = {"wis": -1}
    assert stage_steal.passive(maple) == 9
    maple.checks = {}
    assert stage_steal.passive(maple) == 15


def test_a_failure_moves_nothing_and_says_who_caught_whom():
    stage = stage_with(1)
    before = copy.deepcopy(stage.game.figures["roman"])
    out = stage.steal("roman", "maple")
    assert out["ok"] is False and stage.game.figures["roman"] == before
    assert kinds_of(stage.take()) == ["roll"]
    assert (
        out["fact"] == "Maple Crumbsworth catches Roman with a hand reaching for the gooseberry pie: nothing was taken."
    )


def test_the_pack_comes_first_then_the_stock_then_a_held_thing():
    stage = stage_with(20, 20, 20)
    maple = stage.game.figures["maple"]
    maple.pack = [Held("shiny-button")]
    maple.holds = {"right": Held("pie")}
    assert stage_steal.takeable(stage, maple) == ["shiny-button", "gooseberry-pie", "pie"]
    assert stage.steal("roman", "maple")["item"] == "shiny-button" and maple.pack == []
    assert stage.steal("roman", "maple", "pie")["item"] == "pie" and maple.holds == {}


def test_a_weapon_or_a_shield_in_the_hand_is_never_taken():
    stage = stage_with()
    nib = stage.game.figures["nib"]
    nib.holds = {"right": Held("dagger"), "left": Held("shield")}
    nib.cell = (24, 23)
    assert stage_steal.takeable(stage, nib) == []
    refused(stage, "Nib carries nothing to steal.", target="nib")
    with pytest.raises(Refused, match="no dagger to steal"):
        stage.steal("roman", "maple", "dagger")


def test_a_held_pie_is_taken_from_the_hand_it_is_in():
    stage = stage_with(20, heroes={"roman": "L23", "nina": "B2"})  # beside Nib (K23), who holds two pies
    out = stage.steal("roman", "nib")
    nib = stage.game.figures["nib"]
    assert out["item"] == "pie" and len(nib.holds) == 1
    assert stage.game.figures["roman"].pack[-1] == Held("pie")


def test_the_refusals():
    stage = stage_with()
    refused(stage, "Folio carries nothing to steal.", target="folio")
    refused(stage, "Roman cannot steal from Nina, a hero of the party.", target="nina")
    refused(stage, "Maple Crumbsworth has no pie to steal: there is gooseberry-pie.", item="pie")
    stage.game.figures["maple"].down = True
    refused(stage, "Maple Crumbsworth is down.")
    stage.game.figures["maple"].down = False
    stage.game.figures["roman"].down = True
    refused(stage, "Roman is down.")


def test_not_in_a_fight():
    stage = stage_with()
    stage.game.fight = Fight(order=["roman", "nina", "nib"], move_left=6)
    refused(stage, "Not in a fight.")


def test_only_a_hero_steals():
    stage = stage_with()
    with pytest.raises(Refused, match="Only a hero steals."):
        stage.steal("nib", "maple")


def test_a_hero_farther_away_walks_up_beside_the_figure_first():
    stage = stage_with(20, heroes={"roman": "T22", "nina": "B2"})
    stage.steal("roman", "maple")
    roman, maple = stage.game.figures["roman"], stage.game.figures["maple"]
    assert max(abs(roman.cell[0] - maple.cell[0]), abs(roman.cell[1] - maple.cell[1])) <= 1
    assert kinds_of(stage.take()) == ["walk", "roll", "give"]


def test_too_far_when_the_walk_cannot_bring_the_hero_beside(monkeypatch):
    def blocked(self, who, goal, budget=None, dash=False):
        raise Refused("Maple is out of reach.")

    monkeypatch.setattr(Stagehand, "walk", blocked)
    refused(
        stage_with(heroes={"roman": "T22", "nina": "B2"}), "Roman is too far from Maple Crumbsworth to steal anything."
    )
