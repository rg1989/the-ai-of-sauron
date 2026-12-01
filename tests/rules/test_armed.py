"""A hero attacks only with what it has (play-1 hand run: Roman dropped his quarterstaff in the tower, yet the attack
bar still offered it and the server rolled "attack quarterstaff"; the dagger Nina gave him showed only as a thrown
dagger). A weapon attack needs its weapon in a hand or the pack; a held weapon that has only a thrown attack can
also stab. Creatures keep their own attacks (claws need no item)."""

import random
from dataclasses import replace

from game.rules.armed import attacks_of
from game.rules.attack import resolve
from game.rules.sheets import refresh
from game.state.model import Fight, Held
from game.state.view import snapshot
from tests.table.real_world import real_content, real_game


def ids(fig, content) -> list[str]:
    return [a.id for a in attacks_of(fig, content)]


def test_a_hero_starts_with_the_weapons_of_its_sheet():
    game, content = real_game(), real_content()
    roman = game.figures["roman"]
    assert roman.holds["right"].item == "quarterstaff"
    assert [h.item for h in roman.pack] == ["dagger", "dagger"]  # the wizard's kit: 2 daggers
    assert ids(roman, content)[:3] == ["quarterstaff", "dagger", "dagger-thrown"]  # the dagger is drawn to strike
    assert ids(roman, content)[-1] == "unarmed-strike"


def test_a_dropped_weapon_is_not_an_attack_any_more():
    game, content = real_game(), real_content()
    roman = game.figures["roman"]
    del roman.holds["right"]
    assert "quarterstaff" not in ids(roman, content)
    assert "fire-bolt" in ids(roman, content)


def test_the_server_refuses_an_attack_with_a_weapon_not_to_hand():
    game, content = real_game({"roman": "L23", "nina": "J23"}), real_content()
    del game.figures["roman"].holds["right"]
    game.fight = Fight(order=["roman", "nib"], move_left=6)
    found = resolve(game, content, "roman", "nib", "quarterstaff", random.Random(1))
    assert found == "Roman has no quarterstaff to hand."


def test_a_held_dagger_also_stabs():
    game, content = real_game(), real_content()
    roman = game.figures["roman"]
    roman.holds["right"] = Held("dagger")
    roman.pack = []
    refresh(game, content, roman)
    found = {a.id: a for a in attacks_of(roman, content)}
    assert found["dagger"].kind == "melee" and found["dagger"].reach == 1 and found["dagger"].use == "dagger"
    assert "dagger-thrown" in found and "quarterstaff" not in found


def test_a_held_javelin_that_the_sheet_only_throws_thrusts_as_a_spear():
    game, content = real_game(), real_content()
    roman = game.figures["roman"]
    throw = next(a for a in roman.attacks if a.id == "dagger-thrown")
    roman.attacks = [replace(throw, id="javelin-thrown", name="thrown javelin")]  # a figure made by hand
    roman.holds = {"right": Held("javelin")}
    found = {a.id: a for a in attacks_of(roman, content)}
    assert found["javelin"].kind == "melee" and found["javelin"].use == "spear"
    assert found["javelin-thrown"].use == "thrown"


def test_creatures_keep_their_own_attacks():
    game, content = real_game(), real_content()
    nib = game.figures["nib"]
    assert attacks_of(nib, content) == nib.attacks


def test_the_snapshot_lists_only_the_attacks_to_hand():
    game, content = real_game(), real_content()
    del game.figures["roman"].holds["right"]
    shown = snapshot(game, content, {"open": True, "why": "", "busy": None}, ())
    roman = next(f for f in shown["figures"] if f["id"] == "roman")
    assert "quarterstaff" not in [a["id"] for a in roman["attacks"]]


def test_a_pack_weapon_is_readied_with_both_hands_full():
    game, content = real_game({"roman": "L23", "nina": "J23"}), real_content()
    roman = game.figures["roman"]
    roman.holds["left"] = Held("pie")
    refresh(game, content, roman)
    game.fight = Fight(order=["roman", "nib"], move_left=6)
    assert "dagger-thrown" in ids(roman, content)
    found = resolve(game, content, "roman", "nib", "dagger-thrown", random.Random(1))
    assert isinstance(found, dict)  # the staff and the pie are stowed, the dagger readied and thrown
    assert roman.holds == {"right": Held("quarterstaff"), "left": Held("pie")}  # and both back once it is gone
    assert [h.item for h in roman.pack] == ["dagger"]


def test_a_held_two_handed_weapon_stows_a_pie_but_is_refused_beside_a_shield():
    game, content = real_game({"dottie-ironmuffin": "L23", "nina": "J23"}), real_content()
    dottie = game.figures["dottie-ironmuffin"]
    dottie.holds["left"] = Held("pie")
    refresh(game, content, dottie)
    game.fight = Fight(order=["dottie-ironmuffin", "nib"], move_left=6)
    game.figures["nib"].hp = game.figures["nib"].max_hp = 99  # still standing for the second blow
    assert "greatsword" in ids(dottie, content)
    found = resolve(game, content, "dottie-ironmuffin", "nib", "greatsword", random.Random(1))
    assert isinstance(found, dict), found
    assert dottie.holds == {"right": Held("greatsword")} and "pie" in [h.item for h in dottie.pack]
    dottie.holds["left"] = Held("shield")
    refresh(game, content, dottie)
    game.fight.action_used = False
    found = resolve(game, content, "dottie-ironmuffin", "nib", "greatsword", random.Random(1))
    assert found == "Dottie Ironmuffin needs both hands for the greatsword: the other hand is full."
