"""Weapon rules of the SRD 5.2.1 the audit found missing: Heavy (disadvantage under Strength or Dexterity 13), Nick
(the Light extra attack inside the Attack action, once a turn), masteries not in play tagged so. Real content: Well
Lane, Nib at K23."""

from game.rules import picks, weapons
from game.rules.attack import resolve
from game.rules.sheet import prof_of
from game.rules.sheets import refresh
from game.state.item_view import item_view
from game.state.model import Fight, Held
from tests.rules.boards import Dice
from tests.rules.test_casting import board


def _holding(game, content, hero, **hands):
    fig = game.figures[hero]
    fig.holds = {hand: Held(item) for hand, item in hands.items()}
    refresh(game, content, fig)
    return fig


def test_a_heavy_weapon_under_strength_13_rolls_with_disadvantage_and_says_so():
    game, content = board({"roman": "L23", "nina": "B2"})
    _holding(game, content, "roman", right="greatsword")
    result = resolve(game, content, "roman", "nib", "greatsword", Dice(15, 3))
    assert result["roll"]["rolls"] == [15, 3] and result["dis"] and not result["hit"]
    assert "Heavy: disadvantage (Strength under 13)" in result["notes"]


def test_a_strong_hero_swings_a_greatsword_on_one_die():
    game, content = board({"dottie-ironmuffin": "L23", "nina": "B2"})
    result = resolve(game, content, "dottie-ironmuffin", "nib", "greatsword", Dice(15, 3, 3, 3, 3))
    assert result["roll"]["rolls"] == [15] and not any("Heavy" in n for n in result["notes"])


def test_the_sheet_row_and_the_item_card_say_the_heavy_rule():
    game, content = board({"roman": "L23", "nina": "B2"})
    sheet = game.sheets.get("roman") or content.heroes["roman"]
    rows = weapons.weapon_attacks(sheet, {"right": Held("greatsword")}, [], content, prof_of(1))
    assert "Heavy: disadvantage (Strength under 13)" in rows[0]["notes"]
    assert "Heavy: disadvantage under Strength 13" in item_view(content, Held("greatsword"), False)["lines"]
    assert "Heavy: disadvantage under Dexterity 13" in item_view(content, Held("longbow"), False)["lines"]


def test_nick_makes_the_extra_light_attack_part_of_the_attack_action_once_a_turn():
    game, content = board({"krug-fernhollow": "L23", "nina": "B2"})
    game.figures["nib"].hp = game.figures["nib"].max_hp = 40
    game.fight = Fight(order=["krug-fernhollow", "nina", "nib", "gorp"], move_left=6)
    _holding(game, content, "krug-fernhollow", right="shortsword", left="scimitar")
    resolve(game, content, "krug-fernhollow", "nib", "shortsword", Dice(1))
    extra = resolve(game, content, "krug-fernhollow", "nib", "scimitar-offhand", Dice(1))
    assert isinstance(extra, dict) and not game.fight.bonus_used
    again = resolve(game, content, "krug-fernhollow", "nib", "scimitar-offhand", Dice(1))
    assert again == "Krug Fernhollow has already made the extra attack of a light weapon this turn."


def test_masteries_not_in_play_are_tagged_on_the_card_and_in_the_pick():
    game, content = board({"dottie-ironmuffin": "L23", "nina": "B2"})
    assert "Topple (not in play yet)" in item_view(content, Held("quarterstaff"), False)["lines"][-1]
    assert item_view(content, Held("dagger"), False)["lines"][-1].endswith("Nick")
    sheet = game.sheets.get("dottie-ironmuffin") or content.heroes["dottie-ironmuffin"]
    options = {o["id"]: o["text"] for o in picks.OPTIONS["mastery"](sheet, content, {})}
    assert options["quarterstaff"].startswith("Topple (not in play yet):")
    assert options["dagger"].startswith("Nick:")
