"""Damage types (SRD 5.2.1): Immunity takes none of that damage, Resistance halves it (round down). A creature's
come from its stat block (content/catalog/kinds.json), a hero's from its species. Real content: Well Lane, Nib at
K23 made into each creature in turn."""

from game.rules.attack import resolve
from game.rules.events import Events
from game.rules.harm import hurt
from tests.rules.boards import Dice
from tests.rules.test_casting import board

FAR = {"pyrrick-kettlescale": "I19", "nina": "B2"}


def test_fire_bolt_on_a_steam_mephit_hits_for_no_damage_and_says_why():
    game, content = board({"roman": "I19", "nina": "B2"})
    nib = game.figures["nib"]
    nib.kind, nib.hp, nib.max_hp = "steam-mephit", 21, 21
    result = resolve(game, content, "roman", "nib", "fire-bolt", Dice(10, 6))
    assert result["damage"] == 0 and nib.hp == 21 and ("hit", "nib") in result["events"]
    assert "Fire: Nib is immune" in result["strikes"][0]["notes"]


def test_poison_spray_on_a_giant_badger_deals_half():
    game, content = board(FAR)
    nib = game.figures["nib"]
    nib.kind, nib.hp, nib.max_hp = "giant-badger", 15, 15
    result = resolve(game, content, "pyrrick-kettlescale", "nib", "poison-spray", Dice(15, 9))
    assert result["damage"] == 4 and nib.hp == 11
    assert "Poison: Nib resists (4 damage, not 9)" in result["strikes"][0]["notes"]


def test_acid_splash_does_nothing_to_a_gelatinous_cube_or_a_mimic():
    for kind in ("gelatinous-cube", "mimic"):
        game, content = board(FAR)
        nib = game.figures["nib"]
        nib.kind, nib.hp, nib.max_hp = kind, 50, 50
        result = resolve(game, content, "pyrrick-kettlescale", "nib", "acid-splash", Dice(1, 5))
        assert result["damage"] == 0 and nib.hp == 50


def test_a_dwarf_resists_poison_and_a_red_dragonborn_fire():
    game, content = board({"dottie-ironmuffin": "L23", "pyrrick-kettlescale": "I19"})
    told = Events(None)
    assert hurt(game, content, game.figures["dottie-ironmuffin"], 9, told, dtype="poison")[0] == 4
    assert hurt(game, content, game.figures["pyrrick-kettlescale"], 7, told, dtype="fire")[0] == 3
    assert hurt(game, content, game.figures["pyrrick-kettlescale"], 7, told, dtype="cold")[0] == 7


def test_a_hit_for_no_damage_still_hits_and_says_no_damage():
    game, content = board({"roman": "L23", "nina": "B2"})
    nib = game.figures["nib"]
    result = resolve(game, content, "roman", "nib", "unarmed-strike", Dice(15))
    assert result["hit"] and result["damage"] == 0 and nib.hp == nib.max_hp
    assert ("hit", "nib") in result["events"] and "Nib takes no damage" in result["notes"]
