"""What a hero's features add at roll time (SRD 5.2.1), said in the roll's notes: Improved Critical, Savage Attacker,
Great Weapon Fighting, Sneak Attack, Colossus Slayer, Luck and Relentless Endurance. Real content, Well Lane (Nib at
K23 with AC 7 and 5 hit points at story, Gorp at M24)."""

from game.rules import features
from game.rules.attack import resolve
from game.state.model import Fight
from tests.rules.boards import Dice
from tests.table.real_world import real_content, real_game


def fighting(heroes: dict, first: str, move: int = 6):
    game = real_game(heroes)
    game.fight = Fight(order=[first] + [h for h in heroes if h != first] + ["nib", "gorp"], move_left=move)
    return game, real_content()


def give(game, hero: str, *, features_=(), feats=(), level=None) -> None:
    from game.rules.sheets import refresh

    sheet = features.own(game, real_content(), hero)
    sheet["features"] = [*sheet["features"], *features_]
    sheet["feats"] = [*sheet["feats"], *feats]
    if level:
        sheet["level"] = level
    refresh(game, real_content(), game.figures[hero])


def test_improved_critical_crits_on_19_and_savage_attacker_keeps_the_better_damage():
    game, content = fighting({"dottie-ironmuffin": "L23", "nina": "J23"}, "dottie-ironmuffin")
    give(game, "dottie-ironmuffin", features_=["improved-critical"])
    blow = resolve(game, content, "dottie-ironmuffin", "nib", "greatsword", Dice(19, 1, 1, 1, 1, 2, 2, 2, 2))
    assert blow["crit"] and blow["damage"] == 11
    assert "Savage Attacker: rolled 7 and 11, kept the higher" in blow["notes"]


def test_without_improved_critical_a_19_is_a_plain_hit():
    game, content = fighting({"dottie-ironmuffin": "L23", "nina": "J23"}, "dottie-ironmuffin")
    blow = resolve(game, content, "dottie-ironmuffin", "nib", "greatsword", Dice(19, 1, 1, 2, 2))
    assert blow["hit"] and not blow["crit"] and blow["damage"] == 7


def test_great_weapon_fighting_counts_a_1_or_2_as_3():
    game, content = fighting({"dottie-ironmuffin": "L23", "nina": "J23"}, "dottie-ironmuffin")
    give(game, "dottie-ironmuffin", feats=["great-weapon-fighting"])
    blow = resolve(game, content, "dottie-ironmuffin", "nib", "greatsword", Dice(15, 1, 2, 1, 1))
    assert blow["damage"] == 9 and "Great Weapon Fighting: a 1 or 2 counts as 3" in blow["notes"]


def test_sneak_attack_with_an_ally_beside_the_target_once_a_turn():
    game, content = fighting({"tansy-tumbletoe": "L23", "nina": "J23"}, "tansy-tumbletoe")
    game.figures["nib"].hp = 30
    blow = resolve(game, content, "tansy-tumbletoe", "nib", "shortsword", Dice(15, 4, 3))
    assert blow["damage"] == 10 and "Sneak Attack: +3 (1d6)" in blow["notes"]
    game.fight.action_used = False
    again = resolve(game, content, "tansy-tumbletoe", "nib", "shortsword", Dice(15, 15, 4))
    assert again["damage"] == 7 and not any("Sneak" in n for n in again["notes"])


def test_sneak_attack_when_advantage_and_disadvantage_cancel_and_an_ally_is_beside():
    """SRD 5.2.1: both cancel, so the roll has no disadvantage and the ally beside the target is enough."""
    game, content = fighting({"tansy-tumbletoe": "L23", "nina": "J23"}, "tansy-tumbletoe")
    game.figures["nib"].hp = 30
    game.fight.aimed = True
    game.fight.sapped["tansy-tumbletoe"] = "nib"
    blow = resolve(game, content, "tansy-tumbletoe", "nib", "shortsword", Dice(15, 4, 3))
    assert blow["roll"]["rolls"] == [15] and "Sneak Attack: +3 (1d6)" in blow["notes"]


def test_no_sneak_attack_without_advantage_or_an_ally_beside_the_target():
    game, content = fighting({"tansy-tumbletoe": "L23", "nina": "B2"}, "tansy-tumbletoe")
    blow = resolve(game, content, "tansy-tumbletoe", "nib", "shortsword", Dice(15, 4))
    assert blow["damage"] == 7 and not blow["notes"][1:]


def test_sneak_attack_grows_to_2d6_at_level_3():
    game, content = fighting({"tansy-tumbletoe": "L23", "nina": "J23"}, "tansy-tumbletoe")
    give(game, "tansy-tumbletoe", level=3)
    game.figures["nib"].hp = 30
    blow = resolve(game, content, "tansy-tumbletoe", "nib", "shortsword", Dice(15, 4, 3, 3))
    assert "Sneak Attack: +6 (2d6)" in blow["notes"]


def test_colossus_slayer_adds_1d8_against_a_creature_already_hurt():
    game, content = fighting({"krug-fernhollow": "L23", "nina": "B2"}, "krug-fernhollow")
    give(game, "krug-fernhollow", features_=["colossus-slayer"])
    game.figures["nib"].hp, game.figures["nib"].max_hp = 20, 30
    blow = resolve(game, content, "krug-fernhollow", "nib", "scimitar", Dice(15, 3, 3, 5))
    assert blow["damage"] == 11 and "Colossus Slayer: +5 (1d8)" in blow["notes"]


def test_a_halflings_luck_rolls_a_1_again():
    game, content = fighting({"tansy-tumbletoe": "L23", "nina": "B2"}, "tansy-tumbletoe")
    blow = resolve(game, content, "tansy-tumbletoe", "nib", "shortsword", Dice(1, 15, 4))
    assert blow["hit"] and blow["roll"]["natural"] == 15


def test_relentless_endurance_holds_an_orc_at_1_hit_point_once():
    game, content = fighting({"krug-fernhollow": "L23", "nina": "B2"}, "krug-fernhollow")
    game.fight = Fight(order=["nib", "krug-fernhollow", "nina", "gorp"], move_left=6)
    krug = game.figures["krug-fernhollow"]
    krug.hp = 1
    blow = resolve(
        game, content, "nib", "krug-fernhollow", "claws", Dice(20, 20, 2, 2)
    )  # pack tactics: Gorp stands beside Krug
    assert krug.hp == 1 and not krug.down
    assert "Relentless Endurance: Krug Fernhollow drops to 1 hit point instead" in blow["notes"]
    game.fight.action_used = False
    resolve(
        game, content, "nib", "krug-fernhollow", "claws", Dice(20, 20, 2, 2)
    )  # pack tactics: Gorp stands beside Krug
    assert krug.down
