"""Casting by the SRD 5.2.1 (game/rules/casting.py, spell_strikes.py): spell attacks, saves, spheres, sure hits,
heals, slots, upcasting and one slot a turn. Real content: Well Lane, Nib (a kobold, Dex save +2) at K23, Gorp at
M24, at the story level (a foe's AC 12 - 5 = 7)."""

import copy

from game.rules import features, spellbook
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


def at_level(game, hero: str, level: int) -> dict:
    sheet = features.own(game, real_content(), hero)
    sheet["level"] = level
    refresh(game, real_content(), game.figures[hero])
    return sheet


def test_fire_bolt_is_a_spell_attack_against_the_ac_and_takes_no_slot():
    game, content = board({"roman": "I19", "nina": "J23"})
    result = resolve(game, content, "roman", "nib", "fire-bolt", Dice(10, 6))
    assert result["spell"] == "fire-bolt" and result["slot"] == 0
    strike = result["strikes"][0]
    assert strike["what"] == "attack" and strike["roll"]["total"] == 15 and strike["roll"]["target_ac"] == 7
    assert result["damage"] == 6 and game.figures["nib"].status == "caught"
    assert ("strike", 0) == result["events"][0] and ("hit", "nib") in result["events"]
    assert spellbook.slots_left(content, game.sheets["roman"]) == {1: 2}


def test_magic_missile_spends_the_lowest_slot_and_none_is_left_after_two():
    game, content = board({"roman": "I19", "nina": "J23"})
    game.figures["gorp"].hp = game.figures["gorp"].max_hp = 40
    first = resolve(game, content, "roman", "gorp", "magic-missile", Dice(1, 1, 1))
    assert first["damage"] == 6 and first["slot"] == 1 and first["strikes"][0]["what"] == "damage"
    resolve(game, content, "roman", "gorp", "magic-missile", Dice(1, 1, 1))
    assert game.sheets["roman"]["spent"]["slots"] == {"1": 2}
    refused = resolve(game, content, "roman", "gorp", "magic-missile", Dice())
    assert refused == "Roman has no spell slot left for Magic Missile: slots come back with a long rest."


def test_a_higher_slot_casts_one_more_dart_for_each_level_above():
    game, content = board({"roman": "I19", "nina": "J23"})
    game.figures["gorp"].hp = game.figures["gorp"].max_hp = 40
    assert "no level 2 spell slot" in resolve(game, content, "roman", "gorp", "magic-missile", Dice(), slot=2)
    at_level(game, "roman", 3)
    result = resolve(game, content, "roman", "gorp", "magic-missile", Dice(1, 1, 1, 1), slot=2)
    assert result["damage"] == 8 and result["slot"] == 2
    assert game.sheets["roman"]["spent"]["slots"] == {"2": 1}


def test_one_spell_slot_a_turn_but_a_cantrip_after_it_is_fine():
    game, content = board({"nina": "J23", "roman": "I19"}, first="nina")
    game.figures["roman"].hp = 3
    word = resolve(game, content, "nina", "roman", "healing-word", Dice(2, 2))
    assert word["healed"] == 5 and game.fight.bonus_used and not game.fight.action_used  # 2d4 + Cha 3, 8 at most
    game.figures["roman"].hp = 3
    assert resolve(game, content, "nina", "roman", "cure-wounds", Dice()) == (
        "Nina has already cast a spell with a spell slot this turn."
    )
    mocked = resolve(game, content, "nina", "nib", "vicious-mockery", Dice(3, 5))
    assert isinstance(mocked, dict) and mocked["strikes"][0]["what"] == "save"


def test_sacred_flame_is_a_dexterity_save_against_the_spell_save_dc_and_no_damage_on_a_save():
    game, content = board({"sister-marigold-sunbeam": "I19", "nina": "J23"})
    saved = resolve(game, content, "sister-marigold-sunbeam", "nib", "sacred-flame", Dice(5, 12))
    strike = saved["strikes"][0]
    assert (strike["roll"]["ability"], strike["roll"]["total"], strike["roll"]["dc"]) == ("dex", 14, 13)
    assert strike["saved"] is True and strike["damage"] == 0 and ("miss", "nib") in saved["events"]
    failed = resolve(game, content, "sister-marigold-sunbeam", "nib", "sacred-flame", Dice(5, 4))
    assert failed["strikes"][0]["saved"] is False and failed["damage"] == 5
    assert game.figures["nib"].status == "caught"


def test_inflict_wounds_is_a_touch_and_halves_its_damage_on_a_save():
    game, content = board({"sister-marigold-sunbeam": "K24", "nina": "J23"})
    features.own(game, content, "sister-marigold-sunbeam")["spells"]["prepared"][2] = "inflict-wounds"
    refresh(game, content, game.figures["sister-marigold-sunbeam"])
    game.figures["nib"].hp = game.figures["nib"].max_hp = 30
    result = resolve(game, content, "sister-marigold-sunbeam", "nib", "inflict-wounds", Dice(6, 4, 19))
    assert result["strikes"][0]["saved"] is True and result["damage"] == 5 and result["strikes"][0]["half"]


def test_shatter_reaches_every_creature_within_two_squares_and_halves_on_a_save():
    game, content = board({"roman": "I19", "nina": "B2"})
    at_level(game, "roman", 3)
    game.sheets["roman"]["spells"]["prepared"].append("shatter")
    game.sheets["roman"]["spells"]["book"].append("shatter")
    refresh(game, content, game.figures["roman"])
    game.figures["folio"].cell = (30, 30)
    for foe in ("nib", "gorp"):
        game.figures[foe].hp = game.figures[foe].max_hp = 30
    result = resolve(game, content, "roman", "nib", "shatter", Dice(4, 4, 4, 2, 15))
    assert [s["target"] for s in result["strikes"]] == ["nib", "gorp"]
    assert [s["damage"] for s in result["strikes"]] == [12, 6]  # Nib fails (2 - 1), Gorp saves (15 - 1): half
    assert result["slot"] == 2


def test_a_sphere_that_would_catch_a_neutral_figure_is_refused():
    game, content = board({"roman": "I19", "nina": "B2"})
    game.figures["maple"].cell = (10, 21)
    found = resolve(game, content, "roman", "nib", "acid-splash", Dice())
    assert found == "The acid splash would catch Maple Crumbsworth, who is no foe."


def test_cure_wounds_heals_2d8_and_the_modifier_by_touch_closing_in_on_the_turn():
    game, content = board({"nina": "I22", "roman": "J19"}, first="nina")  # not beside Nib: no free swing
    game.figures["roman"].hp = 1
    result = resolve(game, content, "nina", "roman", "cure-wounds", Dice(1, 1))
    assert result["events"][0][0] == "step" and result["healed"] == 5 and game.figures["roman"].hp == 6


def test_disciple_of_life_adds_two_and_the_slot_level_to_a_heal_with_a_slot():
    game, content = board({"sister-marigold-sunbeam": "K24", "nina": "J23"})
    sheet = at_level(game, "sister-marigold-sunbeam", 3)
    sheet["features"] = [*sheet["features"], "disciple-of-life"]
    game.figures["nina"].hp = 1
    result = resolve(game, content, "sister-marigold-sunbeam", "nina", "healing-word", Dice(1, 1))
    assert result["healed"] == 1 + 1 + 3 + 3 and "Disciple of Life: +3" in result["notes"]


def test_potent_cantrip_deals_half_damage_on_a_save():
    game, content = board({"roman": "I19", "nina": "B2"})
    sheet = copy.deepcopy(content.heroes["roman"])
    sheet["features"].append("potent-cantrip")
    game.sheets["roman"] = sheet
    game.figures["nib"].hp = game.figures["nib"].max_hp = 30
    result = resolve(game, content, "roman", "nib", "acid-splash", Dice(5, 20))
    assert result["strikes"][0]["saved"] and result["damage"] == 2
    assert "Potent Cantrip: half damage on the save" in result["notes"]


def test_ice_knife_hits_then_bursts_on_the_square_of_its_target():
    game, content = board({"roman": "I19", "nina": "B2"})
    for foe in ("nib", "gorp"):
        game.figures[foe].hp = game.figures[foe].max_hp = 30
    game.figures["gorp"].cell = (11, 22)
    result = resolve(game, content, "roman", "nib", "ice-knife", Dice(15, 4, 3, 3, 2, 18))
    assert [(s["what"], s["target"], s["damage"]) for s in result["strikes"]] == [
        ("attack", "nib", 4), ("save", "nib", 6), ("save", "gorp", 0),
    ]  # fmt: skip


def test_the_turn_bar_says_a_spells_group_level_slots_and_casts_left():
    from game.state.view import snapshot

    game, content = board({"krug-fernhollow": "I19", "nina": "J23"})
    snap = snapshot(game, content, {"open": True, "why": "", "busy": None}, ())
    krug = next(f for f in snap["figures"] if f["id"] == "krug-fernhollow")
    mark = next(a for a in krug["attacks"] if a["id"] == "hunters-mark")
    assert (mark["group"], mark["level"], mark["cost"], mark["aim"]) == ("spell", 1, "bonus", "foe")
    assert (mark["left"], mark["slots"], mark["free"]) == (4, [1], 2)  # two slots and two casts with no slot
    nina = next(f for f in snap["figures"] if f["id"] == "nina")
    mockery = next(a for a in nina["attacks"] if a["id"] == "vicious-mockery")
    assert (mockery["group"], mockery["level"], mockery["left"]) == ("cantrip", 0, None)


def test_scorching_rays_go_on_to_the_nearest_foe_once_their_target_is_caught():
    game, content = board({"roman": "I19", "nina": "B2"})
    sheet = at_level(game, "roman", 3)
    sheet["spells"]["book"].append("scorching-ray")
    sheet["spells"]["prepared"].append("scorching-ray")
    refresh(game, content, game.figures["roman"])
    game.figures["gorp"].hp = game.figures["gorp"].max_hp = 40
    result = resolve(game, content, "roman", "nib", "scorching-ray", Dice(15, 3, 3, 15, 1, 1, 15, 2, 2))
    assert [(s["target"], s["damage"]) for s in result["strikes"]] == [("nib", 6), ("gorp", 2), ("gorp", 4)]
    assert game.figures["nib"].status == "caught" and game.figures["gorp"].hp == 34


def test_ice_knife_bursts_where_it_struck_even_when_its_target_is_caught():
    game, content = board({"roman": "I19", "nina": "B2"})
    game.figures["gorp"].cell = (11, 22)
    game.figures["gorp"].hp = game.figures["gorp"].max_hp = 30
    result = resolve(game, content, "roman", "nib", "ice-knife", Dice(15, 9, 3, 3, 2))
    assert game.figures["nib"].status == "caught"
    assert [(s["what"], s["target"], s["damage"]) for s in result["strikes"]] == [
        ("attack", "nib", 9),
        ("save", "gorp", 6),
    ]
