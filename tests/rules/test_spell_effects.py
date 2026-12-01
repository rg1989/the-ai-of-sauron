"""Spells that last (game/rules/spell_effects.py) and Concentration (game/rules/concentration.py), by the SRD 5.2.1:
Bless, Shield of Faith, Mage Armor, Hunter's Mark, Divine Smite, Aid; one Concentration spell at a time, a
Constitution save when hurt, lost when the caster goes down; lasting spells end with the fight or a rest."""

from game.rules import features, spell_effects, spellbook
from game.rules.attack import resolve
from game.rules.sheets import refresh
from game.state.model import Fight
from tests.rules.boards import Dice
from tests.table.real_world import real_content, real_game


def board(heroes: dict, first: str | None = None):
    game = real_game(heroes)
    if first:
        game.fight = Fight(order=[first] + [h for h in heroes if h != first] + ["nib", "gorp"], move_left=6)
    return game, real_content()


def kinds(fig) -> list[str]:
    return [e["kind"] for e in fig.effects]


def test_bless_reaches_the_target_and_the_two_nearest_friends_and_adds_1d4_to_an_attack_roll():
    game, content = board({"sister-marigold-sunbeam": "I21", "nina": "J23", "roman": "I19"})
    result = resolve(game, content, "sister-marigold-sunbeam", "nina", "bless", Dice())
    assert result["free"] is True and result["slot"] == 0  # Magic Initiate's cast with no slot
    blessed = [f.id for f in game.figures.values() if "bless" in kinds(f)]
    assert sorted(blessed) == ["folio", "nina", "sister-marigold-sunbeam"]  # Nina and the two nearest to her
    assert game.figures["sister-marigold-sunbeam"].concentrating == "bless"
    chosen = ["nina", "roman", "sister-marigold-sunbeam"]
    again = resolve(game, content, "sister-marigold-sunbeam", "nina", "bless", Dice(), targets=chosen)
    assert again["slot"] == 1 and sorted(f.id for f in game.figures.values() if "bless" in kinds(f)) == chosen
    game.difficulty = "standard"  # Nib's AC 12: a 5 + 5 misses, the 2 of Bless makes it a hit
    bolt = resolve(game, content, "roman", "nib", "fire-bolt", Dice(5, 2, 4))
    assert "Bless: +2" in bolt["notes"] and bolt["strikes"][0]["roll"]["total"] == 5 + 5 + 2
    assert bolt["hit"] and bolt["damage"] == 4


def test_a_hurt_caster_saves_for_concentration_and_a_failure_ends_the_spell_on_everyone():
    game, content = board({"sister-marigold-sunbeam": "I21", "nina": "J23", "roman": "I19"})
    resolve(game, content, "sister-marigold-sunbeam", "nina", "bless", Dice())
    game.figures["nib"].cell = (9, 21)
    blow = resolve(game, content, "nib", "sister-marigold-sunbeam", "claws", Dice(20, 1, 1, 3, 1))
    lost = next(e for e in blow["events"] if e[0] == "concentration")
    assert lost[1] == "sister-marigold-sunbeam" and lost[2]["dc"] == 10 and lost[2]["kept"] is False
    assert not any("bless" in kinds(f) for f in game.figures.values())
    assert game.figures["sister-marigold-sunbeam"].concentrating == ""


def test_a_second_concentration_spell_ends_the_first_and_going_down_ends_it_too():
    game, content = board({"sister-marigold-sunbeam": "I21", "nina": "J23", "roman": "I19"})
    resolve(game, content, "sister-marigold-sunbeam", "nina", "bless", Dice())
    resolve(game, content, "sister-marigold-sunbeam", "nina", "shield-of-faith", Dice())
    assert kinds(game.figures["nina"]) == ["ac"] and game.figures["nina"].ac == 13 + 2
    assert game.figures["sister-marigold-sunbeam"].concentrating == "shield-of-faith"
    marigold = game.figures["sister-marigold-sunbeam"]
    marigold.hp = 1
    game.figures["nib"].cell = (9, 21)
    resolve(game, content, "nib", "sister-marigold-sunbeam", "claws", Dice(20, 1, 1))
    assert marigold.down and marigold.concentrating == "" and game.figures["nina"].ac == 13


def test_shield_of_faith_ends_when_the_fight_ends():
    game, content = board({"sister-marigold-sunbeam": "I21", "nina": "J23"})
    resolve(game, content, "sister-marigold-sunbeam", "nina", "shield-of-faith", Dice())
    assert game.figures["nina"].ac == 15
    spell_effects.expire(game, content, "fight")
    assert game.figures["nina"].ac == 13 and game.figures["sister-marigold-sunbeam"].concentrating == ""


def test_mage_armor_makes_an_unarmoured_heros_base_ac_13_plus_dexterity_until_a_long_rest():
    game, content = board({"roman": "I19", "nina": "J23"})
    resolve(game, content, "roman", "roman", "mage-armor", Dice())
    assert game.figures["roman"].ac == 13 + 1
    refused = resolve(game, content, "roman", "nina", "mage-armor", Dice())
    assert refused == "Nina wears armour: Mage Armor is for a creature that wears none."
    spell_effects.expire(game, content, "short")
    assert game.figures["roman"].ac == 14
    spell_effects.expire(game, content, "long")
    assert game.figures["roman"].ac == 11


def test_hunters_mark_adds_1d6_to_the_rangers_hits_and_moves_with_no_slot_when_its_quarry_falls():
    game, content = board({"krug-fernhollow": "J22", "nina": "B2"})
    marked = resolve(game, content, "krug-fernhollow", "nib", "hunters-mark", Dice())
    assert marked["free"] is True and "mark" in kinds(game.figures["nib"])
    shot = resolve(game, content, "krug-fernhollow", "nib", "scimitar", Dice(15, 4, 2, 5))
    assert "Hunter's Mark: +5 force" in shot["notes"] and shot["damage"] == 7 + 5
    sheet = game.sheets["krug-fernhollow"]
    moved = resolve(game, content, "krug-fernhollow", "gorp", "hunters-mark", Dice())
    assert isinstance(moved, dict) and "mark" in kinds(game.figures["gorp"])
    assert spellbook.free_left(content, sheet, "hunters-mark") == 1 and spellbook.slots_left(content, sheet) == {1: 2}


def test_divine_smite_follows_a_melee_hit_with_2d8_radiant_once_free_then_with_a_slot():
    game, content = board({"vex-brimbuckle": "K24", "nina": "B2"}, first="vex-brimbuckle")
    sheet = features.own(game, content, "vex-brimbuckle")
    sheet["level"], sheet["features"] = 2, [*sheet["features"], "paladins-smite"]
    refresh(game, content, game.figures["vex-brimbuckle"])
    game.figures["nib"].hp = game.figures["nib"].max_hp = 40
    early = resolve(game, content, "vex-brimbuckle", "nib", "divine-smite", Dice())
    assert early == "Divine Smite comes right after a melee weapon hit on Nib."
    resolve(game, content, "vex-brimbuckle", "nib", "longsword", Dice(15, 4, 2))
    smite = resolve(game, content, "vex-brimbuckle", "nib", "divine-smite", Dice(3, 3))
    assert smite["free"] is True and smite["damage"] == 6 and game.fight.bonus_used
    assert "Divine Smite: +6 radiant" in smite["notes"]
    assert spellbook.free_left(content, sheet, "divine-smite") == 0


def test_aid_raises_the_maximum_and_the_current_hit_points_of_three_for_8_hours():
    game, content = board({"sister-marigold-sunbeam": "I21", "nina": "J23", "roman": "I19"})
    sheet = features.own(game, content, "sister-marigold-sunbeam")
    sheet["level"], sheet["subclass"] = 3, "life-domain"
    sheet["features"] = [*sheet["features"], "life-domain-spells"]
    refresh(game, content, game.figures["sister-marigold-sunbeam"])
    roman_max = game.figures["roman"].max_hp
    result = resolve(game, content, "sister-marigold-sunbeam", "roman", "aid", Dice())
    assert result["slot"] == 2 and len(result["strikes"]) == 3
    assert game.figures["roman"].max_hp == roman_max + 5 and game.figures["roman"].hp == roman_max + 5
    spell_effects.expire(game, content, "long")
    assert game.figures["roman"].max_hp == roman_max and game.figures["roman"].hp == roman_max
