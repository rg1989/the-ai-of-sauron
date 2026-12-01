"""A creature whose weapon was knocked from its hand strikes with its unarmed numbers, not the weapon's (churchyard
play1: Bartos's greataxe fell on the first hit, and he kept swinging +3, 1d10+2). SRD 5.2.1 Unarmed Strike: the
same attack bonus, 1 + the Strength modifier (the weapon's own damage bonus here) bludgeoning damage. A creature
holding its weapon, and one whose attacks are its own (claws), keep them."""

from game.rules.armed import attacks_of
from game.rules.grid import parse_cell
from game.rules.items import drop
from tests.table.real_world import ROOT
from tests.table.test_kind_worlds_play import stage_of


def bartos():
    stage = stage_of(ROOT, "the-invitation", "churchyard", {"krug-fernhollow": "X25"})
    return stage, stage.game.figures["bartos"]


def test_bartos_with_his_greataxe_swings_it():
    stage, fig = bartos()
    (axe,) = attacks_of(fig, stage.content)
    assert (axe.id, axe.to_hit, axe.damage) == ("greataxe", 3, "1d10+2")


def test_bartos_without_it_strikes_unarmed():
    stage, fig = bartos()
    drop(stage.game, "bartos", "right")
    (fist,) = attacks_of(fig, stage.content)
    assert (fist.id, fist.name, fist.to_hit, fist.damage, fist.type) == (
        "unarmed-strike",
        "unarmed strike",
        3,
        "3",
        "bludgeoning",
    )
    assert (fist.kind, fist.reach, fist.use) == ("melee", 1, "unarmed")


def test_a_knocked_out_axe_changes_his_next_blow():
    stage, fig = bartos()
    drop(stage.game, "bartos", "right")
    stage.game.figures["krug-fernhollow"].cell = parse_cell("X25")
    from game.rules import tactics

    plan = tactics.plan(stage.game, stage.content, "bartos")
    assert any(step[0] == "attack" and step[2] == "unarmed-strike" for step in plan)


def test_a_hero_who_drops_a_weapon_is_left_to_the_sheet():
    stage = stage_of(ROOT, "the-invitation", "churchyard", {"krug-fernhollow": "X25"})
    krug = stage.game.figures["krug-fernhollow"]
    before = list(krug.attacks)
    drop(stage.game, "krug-fernhollow", "right")
    assert krug.attacks == before


def test_a_creature_with_its_own_attacks_keeps_them():
    stage = stage_of(ROOT, "the-invitation", "churchyard", {"krug-fernhollow": "X25"})
    wolf = stage.game.figures["wolf-grey"]
    assert [a.id for a in attacks_of(wolf, stage.content)] == [a.id for a in wolf.attacks]
