"""A creature leaves a fight in its own words (churchyard notes, "A bargain cannot end a fight"): a person the act
places may say `"gone": {"slain": "is destroyed", "rested": "has made her bargain and is gone"}`; the DM's facts,
the aftermath, the BOARD's gone row and the lint then use them. Without them the mode's words of
game/rules/defeat.py hold. The DM's catch (befriend or trick) in a fight of a slay act ends the creature and the
fight ends when no foe stands, as a catch does in the first campaign."""

from dataclasses import replace

from game.content import check_gone
from game.dm.acts import apply
from game.dm.acts.base import Ctx
from game.dm.board_gone import gone_lines
from game.dm.lint import lint
from game.dm.reply import Say
from game.rules import defeat
from game.rules.grid import parse_cell
from game.table import creatures, telling
from tests.rules.boards import Dice
from tests.table.act_rules import slay_content, stage_of
from tests.table.real_world import ROOT, kinds_of
from tests.table.test_defeat_stage import KILLING_BLOW, Work
from tests.table.test_kind_worlds_play import stage_of as world_stage

OWN = {"slain": "is destroyed", "rested": "has made her bargain and is gone"}


def own_content(gone=OWN):
    content = slay_content()
    people = dict(content.act.people)
    people["nib"] = replace(people["nib"], gone=dict(gone))
    return replace(content, act=replace(content.act, people=people))


def test_a_slain_creature_with_its_own_words_is_told_in_them():
    stage = stage_of(own_content(), Dice(*KILLING_BLOW))
    result = stage.attack("roman", "nib", "quarterstaff")
    stage.take()
    fact, plain = telling.blow(stage.game, result, "slay", defeat.own_words(stage.content))
    assert "Nib is destroyed." in fact and "dead" not in fact and plain.endswith("Nib is destroyed.")


def test_without_own_words_the_modes_words_hold():
    stage = stage_of(slay_content(), Dice(*KILLING_BLOW))
    result = stage.attack("roman", "nib", "quarterstaff")
    fact, _ = telling.blow(stage.game, result, "slay", defeat.own_words(stage.content))
    assert "Nib is dead." in fact


def test_a_rested_creature_leaves_the_fight_in_its_own_words():
    stage = stage_of(own_content())
    stage.start_fight(["nib"])
    stage.take()
    stage.catch("nib", "befriend")
    assert kinds_of(stage.take())[-1] == "rested"
    work = Work(stage.game, stage.content)
    work.stage = stage
    ask, _ = creatures.close_fight(work)
    assert "Nib has made her bargain and is gone." in ask and "at rest" not in ask


def test_the_board_and_the_lint_use_the_own_words():
    stage = stage_of(own_content())
    stage.catch("nib", "befriend")
    rows = gone_lines(stage.game, stage.content)
    assert "- Nib (nib): has made her bargain and is gone. Gone for good." in rows
    problems = lint(Say("narrator", "Nib laughs and waves."), stage.game, stage.content)
    assert any("Nib has made her bargain and is gone: they are not on the board any more." in p for p in problems)


def test_the_check_takes_only_the_statuses_of_the_acts_mode():
    assert check_gone.problems(own_content()) == []
    caught = own_content({"caught": "is caught"})
    assert check_gone.problems(caught) == [
        "nib: gone names caught, not a way this story ends a creature (slain, rested)"
    ]
    empty = own_content({"slain": ""})
    assert check_gone.problems(empty) == ["nib: gone's slain is a few words after the name, not ''"]


def test_a_person_that_cannot_be_caught_has_no_gone_words():
    content = slay_content()
    people = dict(content.act.people)
    mayor = next(p for p in people.values() if p.kind == "person")
    people[mayor.id] = replace(mayor, gone=dict(OWN))
    content = replace(content, act=replace(content.act, people=people))
    assert check_gone.problems(content) == [
        f"{mayor.id}: gone is for a creature of the catalogue; a person (kind person) is never slain or at rest"
    ]


def test_sabines_bargain_in_her_crypt_ends_the_fight_in_her_words():
    stage = world_stage(ROOT, "the-invitation", "churchyard", {"roman": "AO10", "nina": "AN10"})
    sabine = stage.game.figures["sabine"]
    sabine.zone, sabine.cell, sabine.side = "churchyard", parse_cell("AO8"), "foe"
    stage.start_fight(["sabine"])
    stage.take()
    stage.game.fight.at = stage.game.fight.order.index("nina")
    apply(stage, "catch", {"who": "sabine", "how": "befriend"}, Ctx(hero="nina", said="Go, then. The bargain holds."))
    assert sabine.status == "rested" and creatures.over(stage.game)
    work = Work(stage.game, stage.content)
    work.stage = stage
    ask, _ = creatures.close_fight(work)
    assert "Lady Sabine is gone for good: she has fled the crypt and the valley." in ask and "at rest" not in ask
    assert stage.game.fight is None
