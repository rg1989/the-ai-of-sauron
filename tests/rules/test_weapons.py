"""The weapon attacks of what a hero holds and carries, by the SRD 5.2.1 (docs/heroes.md sections 1 and 2).

Strength, or Dexterity for a ranged weapon and the better of the two for a finesse one; the proficiency bonus only
when trained; versatile in two hands while the other hand is free; two-handed needs both hands; a thrown weapon
also throws. A weapon in the pack can be drawn as part of the attack when a hand is free for it (both hands for a
two-handed one). An Unarmed Strike is always there: 1 + the Strength modifier, bludgeoning.
"""

import copy

from game.rules.weapons import weapon_attacks
from game.state.model import Held
from tests.table.real_world import real_content


def attacks(hero: str, holds=None, pack=None, change=None) -> dict:
    sheet = copy.deepcopy(real_content().heroes[hero])
    if change:
        change(sheet)
    found = weapon_attacks(sheet, holds or {}, pack or [], real_content(), 2)
    return {a["id"]: a for a in found}


def test_a_versatile_staff_in_two_hands_and_in_one():
    both = attacks("roman", holds={"right": Held("quarterstaff")})["quarterstaff"]
    assert (both["to_hit"], both["damage"], both["type"], both["reach"], both["kind"]) == (
        1,
        "1d8-1",
        "bludgeoning",
        1,
        "melee",
    )
    one = attacks("roman", holds={"right": Held("quarterstaff"), "left": Held("pie")})["quarterstaff"]
    assert one["damage"] == "1d6-1"


def test_finesse_takes_the_better_of_strength_and_dexterity_and_a_thrown_weapon_throws():
    found = attacks("roman", holds={"right": Held("dagger")})
    assert (found["dagger"]["to_hit"], found["dagger"]["damage"]) == (3, "1d4+1")
    thrown = found["dagger-thrown"]
    assert (thrown["kind"], thrown["reach"], thrown["range"], thrown["use"]) == ("ranged", 0, 4, "thrown")
    assert thrown["name"] == "thrown dagger"


def test_an_untrained_weapon_gets_no_proficiency_bonus():
    found = attacks("roman", holds={"right": Held("longsword")})
    assert found["longsword"]["to_hit"] == -1  # Strength 8, a wizard is not trained with martial weapons


def test_a_two_handed_weapon_needs_the_other_hand_free():
    assert "greatsword" in attacks("dottie-ironmuffin", holds={"right": Held("greatsword")})
    full = attacks("dottie-ironmuffin", holds={"right": Held("greatsword"), "left": Held("shield")})
    assert "greatsword" not in full


def test_a_pack_weapon_is_readied_into_the_right_hand():
    found = attacks("roman", holds={"right": Held("quarterstaff")}, pack=[Held("dagger")])
    assert ["quarterstaff", "dagger", "dagger-thrown"] == [k for k in found if k != "unarmed-strike"]
    assert found["dagger"]["drawn"] is True and found["quarterstaff"]["drawn"] is False
    assert found["dagger"]["hand"] == "right"  # the staff is stowed (game/rules/readying.py)
    full = attacks("roman", holds={"right": Held("quarterstaff"), "left": Held("pie")}, pack=[Held("dagger")])
    assert "dagger" in full and "dagger-thrown" in full


def test_a_two_handed_pack_weapon_is_not_offered_with_a_shield_on():
    shielded = attacks("krug-fernhollow", holds={"left": Held("shield")}, pack=[Held("longbow"), Held("arrow")])
    assert "longbow" not in shielded
    holding = attacks("krug-fernhollow", holds={"right": Held("scimitar")}, pack=[Held("longbow"), Held("arrow")])
    assert "longbow" in holding  # the scimitar is stowed
    bow = attacks("krug-fernhollow", pack=[Held("longbow"), Held("arrow")])["longbow"]
    assert (bow["to_hit"], bow["damage"], bow["range"], bow["kind"], bow["use"]) == (5, "1d8+3", 30, "ranged", "bow")


def test_the_unarmed_strike_is_always_there():
    strike = attacks("roman")["unarmed-strike"]
    assert (strike["to_hit"], strike["damage"], strike["type"], strike["use"]) == (1, "0", "bludgeoning", "unarmed")
    assert attacks("dottie-ironmuffin")["unarmed-strike"]["damage"] == "4"


def test_archery_adds_two_to_a_ranged_weapon():
    found = attacks(
        "krug-fernhollow", pack=[Held("longbow"), Held("arrow")], change=lambda s: s["feats"].append("archery")
    )
    assert found["longbow"]["to_hit"] == 7


def test_the_notes_name_the_hands_and_a_mastery_the_hero_has():
    staff = attacks("roman", holds={"right": Held("quarterstaff")})["quarterstaff"]
    assert staff["notes"] == "two hands"
    sword = attacks("dottie-ironmuffin", holds={"right": Held("greatsword")})["greatsword"]
    assert sword["notes"] == "two hands · Graze"


def test_a_spear_thrusts_and_a_javelin_used_in_melee_thrusts_too():
    spear = attacks("dottie-ironmuffin", holds={"right": Held("spear")})
    assert (spear["spear"]["use"], spear["spear-thrown"]["use"]) == ("spear", "thrown")
    javelin = attacks("dottie-ironmuffin", holds={"right": Held("javelin")})
    assert (javelin["javelin"]["use"], javelin["javelin"]["kind"]) == ("spear", "melee")
    assert javelin["javelin-thrown"]["use"] == "thrown"


def test_the_greataxe_is_heavy_two_handed_and_its_cleave_is_not_in_play_yet():
    axe = attacks(
        "dottie-ironmuffin", holds={"right": Held("greataxe")}, change=lambda s: s.update(mastery=["greataxe"])
    )["greataxe"]
    assert (axe["damage"], axe["type"], axe["use"], axe["kind"]) == ("1d12+3", "slashing", "axe", "melee")
    assert axe["notes"] == "two hands · Cleave (not in play yet)"
    assert "greataxe" not in attacks("dottie-ironmuffin", holds={"right": Held("greataxe"), "left": Held("shield")})


def test_a_handaxe_hacks_in_melee_and_is_thrown_four_squares():
    found = attacks(
        "dottie-ironmuffin", holds={"right": Held("handaxe")}, change=lambda s: s.update(mastery=["handaxe"])
    )
    assert (found["handaxe"]["use"], found["handaxe"]["damage"], found["handaxe"]["notes"]) == ("axe", "1d6+3", "Vex")
    thrown = found["handaxe-thrown"]
    assert (thrown["use"], thrown["range"], thrown["kind"]) == ("thrown", 4, "ranged")
