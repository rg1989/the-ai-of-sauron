"""A hero's numbers come from its sheet and what it holds and wears, by the SRD 5.2.1 (docs/heroes.md section 1).

Ability modifiers, the proficiency bonus by level, saves, the 18 skills (trained, expertise), passive Perception,
initiative (Alert), speed (a wood elf's 35 ft, heavy armour without its Strength), hit points and Hit Dice, and the
AC of armour, shield, Dexterity and its cap and the Defense style. Armour a hero is not trained in is worn with
the book's price, and the sheet warns in words.
"""

import copy

from game.rules.sheet import mod, numbers, prof_of
from game.state.model import Held
from tests.table.real_world import real_content


def sheet(hero: str) -> dict:
    return copy.deepcopy(real_content().heroes[hero])


def of(hero: str, holds=None, wears=None, pack=None, change=None) -> dict:
    data = sheet(hero)
    if change:
        change(data)
    return numbers(data, holds or {}, wears or {}, pack or [], real_content())


def test_a_modifier_and_the_proficiency_bonus_by_the_book():
    assert [mod(s) for s in (8, 9, 10, 13, 17, 20)] == [-1, -1, 0, 1, 3, 5]
    assert [prof_of(level) for level in (1, 4, 5, 9, 13, 17)] == [2, 2, 3, 4, 5, 6]


def test_roman_unarmoured_wood_elf_wizard():
    got = of("roman", holds={"right": Held("quarterstaff")}, pack=[Held("dagger")])
    assert (got["prof"], got["init"], got["speed"], got["ac"], got["max_hp"]) == (2, 1, 7, 11, 8)
    assert got["ac_from"] == "no armour"
    assert got["passive"] == 13
    assert got["hit_dice"] == {"die": 6, "left": 1, "max": 1}
    arcana = next(s for s in got["skills"] if s["id"] == "arcana")
    assert arcana == {"id": "arcana", "name": "Arcana", "ability": "int", "bonus": 5, "trained": "yes"}
    intel = next(a for a in got["abilities"] if a["id"] == "int")
    assert intel == {"id": "int", "name": "Intelligence", "score": 17, "mod": 3, "save": 5, "trained": True}
    assert got["checks"]["int save"] == 5 and got["checks"]["athletics"] == -1


def test_expertise_adds_the_proficiency_bonus_twice():
    got = of("nettle-quickpocket")
    stealth = next(s for s in got["skills"] if s["id"] == "stealth")
    assert (stealth["bonus"], stealth["trained"]) == (7, "expertise")


def test_alert_adds_the_proficiency_bonus_to_initiative():
    assert of("tansy-tumbletoe")["init"] == 5  # Dex 17: +3, Alert +2


def test_jack_of_all_trades_adds_half_the_bonus_to_untrained_skills():
    got = of("nina", change=lambda s: s["features"].append("jack-of-all-trades"))
    assert got["checks"]["arcana"] == 1  # Int 10: 0, half of 2
    assert got["checks"]["persuasion"] == 5  # trained: the whole bonus, no more


def test_armour_sets_the_ac_with_dexterity_and_its_cap():
    leather = Held("leather-armor")
    assert of("nina", wears={"body": leather})["ac"] == 13  # 11 + Dex 2
    assert of("nina")["ac"] == 12  # no armour: 10 + Dex 2
    shirt = of("sister-marigold-sunbeam", holds={"left": Held("shield")}, wears={"body": Held("chain-shirt")})
    assert shirt["ac"] == 15 and shirt["ac_from"] == "chain shirt, shield"
    assert of("krug-fernhollow", wears={"body": Held("chain-shirt")})["ac"] == 15  # 13 + Dex 3 capped at 2


def test_the_defense_style_adds_one_only_in_armour():
    assert of("dottie-ironmuffin", wears={"body": Held("chain-mail")})["ac"] == 17
    assert of("dottie-ironmuffin")["ac"] == 11  # no armour: 10 + Dex 1, no Defense


def test_heavy_armour_without_its_strength_costs_two_squares_of_speed():
    got = of("roman", wears={"body": Held("chain-mail")})
    assert got["speed"] == 5
    assert any("Strength 13" in w for w in got["warnings"])


def test_untrained_armour_is_worn_with_the_books_price():
    got = of("roman", wears={"body": Held("leather-armor")})
    assert got["ac"] == 12
    assert any("not trained" in w and "spells" in w for w in got["warnings"])


def test_an_untrained_shield_gives_no_ac():
    got = of("roman", holds={"left": Held("shield")})
    assert got["ac"] == 11
    assert any("shield" in w for w in got["warnings"])


def test_hit_points_by_the_book_with_dwarven_toughness():
    assert of("dottie-ironmuffin")["max_hp"] == 13  # d10 + Con 2 + 1
    level_three = of("roman", change=lambda s: s.update(level=3))
    assert level_three["max_hp"] == 8 + 2 * (4 + 2)  # half the d6 plus one, plus Con, each level after the first
    assert level_three["hit_dice"] == {"die": 6, "left": 3, "max": 3}


def test_spent_hit_dice_are_not_left():
    got = of("roman", change=lambda s: s.update(spent={"hit_dice": 1}))
    assert got["hit_dice"]["left"] == 0
