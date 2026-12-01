"""Friends who fight (churchyard notes: "A follower never fights"). A figure that follows the party and has attacks
of its own (Luca after join_party) takes its turn in the fight's order on the party's side, run by the same mind
that runs a foe (game/rules/tactics.py), attacking the party's foes; the foes may go for it too. The DM never moves
it out of turn; at 0 HP it is down, and it comes round when the fight ends, as a person does. A friend with no
attacks (the companion Folio) and a person the act spares stay out, as today."""

import pytest

from game.dm.acts import apply
from game.dm.acts.base import Ctx
from game.rules import allies, fight, tactics
from game.rules.grid import parse_cell
from game.table import creatures
from game.table.refusal import Refused
from tests.rules.boards import Dice
from tests.table.real_world import ROOT, real_stage
from tests.table.test_kind_worlds_play import stage_of


def crypt(luca_at="AP10"):
    """Krug and Nina at the crypt's door side, Sabine by her coffin as a foe, Luca with the party."""
    stage = stage_of(ROOT, "the-invitation", "churchyard", {"krug-fernhollow": "AO11", "nina": "AN11"})
    sabine = stage.game.figures["sabine"]
    sabine.zone, sabine.cell, sabine.side = "churchyard", parse_cell("AO8"), "foe"
    luca = stage.game.figures["luca"]
    luca.zone, luca.cell = "churchyard", parse_cell(luca_at)
    stage.join_party("luca")
    stage.take()
    return stage


def test_luca_with_the_party_fights_and_folio_does_not():
    stage = crypt()
    assert allies.fights(stage.game, stage.content, stage.game.figures["luca"])
    stage.start_fight(["sabine"])
    assert "luca" in stage.game.fight.order
    downs = real_stage()
    assert not allies.fights(downs.game, downs.content, downs.game.figures["folio"])
    downs.start_fight(["nib", "gorp"])
    assert "folio" not in downs.game.fight.order


def test_on_his_turn_luca_goes_for_the_foe():
    stage = crypt()
    stage.start_fight(["sabine"])
    stage.game.fight.at = stage.game.fight.order.index("luca")
    plan = tactics.plan(stage.game, stage.content, "luca")
    assert plan[-1][0] == "attack" and plan[-1][1] == "sabine" and plan[-1][2] == "longsword"
    assert creatures.creature_now(stage.game)  # his turn is played by code, as a foe's


def test_the_foe_may_go_for_him_when_he_stands_nearest():
    stage = crypt("AO9")
    for hero, cell in (("krug-fernhollow", "AH11"), ("nina", "AG11")):
        stage.game.figures[hero].cell = parse_cell(cell)
    stage.start_fight(["sabine"])
    stage.game.fight.at = stage.game.fight.order.index("sabine")
    assert tactics.plan(stage.game, stage.content, "sabine", prefer=tactics.FIGHT)[0][:2] == ("attack", "luca")


def test_the_dm_never_moves_him_out_of_turn():
    stage = crypt()
    stage.start_fight(["sabine"])
    stage.game.fight.at = stage.game.fight.order.index("krug-fernhollow")
    with pytest.raises(Refused, match="moves only on their own turn"):
        apply(stage, "walk", {"who": "luca", "to": "AP12"}, Ctx(hero="krug-fernhollow", said="Luca, go left!"))


def test_at_zero_he_is_down_and_comes_round_when_the_fight_ends():
    stage = crypt()
    stage.start_fight(["sabine"])
    luca = stage.game.figures["luca"]
    luca.hp = 1
    stage.game.fight.at = stage.game.fight.order.index("sabine")
    from game.rules.attack import resolve

    resolve(stage.game, stage.content, "sabine", "luca", "claws", Dice(19, 8))
    assert luca.down and luca.hp == 0 and luca.status == "here"
    fight.finish(stage.game)
    assert not luca.down and luca.hp == 1


def test_a_beaten_party_is_beaten_though_he_stands():
    stage = crypt()
    stage.start_fight(["sabine"])
    for hero in ("krug-fernhollow", "nina"):
        stage.game.figures[hero].hp, stage.game.figures[hero].down = 0, True
    assert creatures.over(stage.game)


def test_a_friend_who_joins_a_fight_under_way_takes_a_place():
    stage = crypt()
    luca = stage.game.figures["luca"]
    luca.zone = "karnholt"
    stage.start_fight(["sabine"])
    assert "luca" not in stage.game.fight.order
    luca.zone = "churchyard"
    assert fight.join(stage.game, "luca", Dice(10), stage.content)
