"""Weapon masteries on the board (SRD 5.2.1): Graze, Vex, Sap, Slow and Push work for a hero with Weapon Mastery and
the weapons it picked; Topple and Nick are not in play yet. Real content, Well Lane (Nib at K23, Gorp at M24)."""

from game.rules import fight, masteries
from game.rules.attack import resolve
from game.rules.sheets import refresh
from game.state.model import Attack, Fight
from tests.rules.boards import Dice
from tests.table.real_world import real_content, real_game


def fighting(heroes: dict, first: str, move: int = 6):
    game = real_game(heroes)
    game.fight = Fight(order=[first] + [h for h in heroes if h != first] + ["nib", "gorp"], move_left=move)
    return game, real_content()


def test_graze_deals_the_strength_modifier_on_a_miss():
    game, content = fighting({"dottie-ironmuffin": "L23", "nina": "B2"}, "dottie-ironmuffin")
    blow = resolve(game, content, "dottie-ironmuffin", "nib", "greatsword", Dice(1))
    assert not blow["hit"] and blow["damage"] == 3 and game.figures["nib"].hp == 2
    assert [e[0] for e in blow["events"]][:2] == ["miss", "hit"]
    assert "Graze: 3 damage on the miss" in blow["notes"]


def test_a_wizard_has_no_mastery_so_no_graze_or_topple():
    game, content = fighting({"roman": "L23", "nina": "B2"}, "roman", move=7)
    blow = resolve(game, content, "roman", "nib", "quarterstaff", Dice(1))
    assert blow["damage"] == 0 and blow["notes"] == []


def test_vex_gives_advantage_on_the_next_attack_against_that_creature_until_the_end_of_the_next_turn():
    game, content = fighting({"tansy-tumbletoe": "L23", "nina": "B2"}, "tansy-tumbletoe")
    game.figures["nib"].hp = 30
    resolve(game, content, "tansy-tumbletoe", "nib", "shortsword", Dice(15, 4))
    assert game.fight.vex["tansy-tumbletoe"] == ["nib", True]
    masteries.turn_ends(game)
    assert game.fight.vex["tansy-tumbletoe"] == ["nib", False]
    masteries.turn_ends(game)
    assert "tansy-tumbletoe" not in game.fight.vex


def test_vex_is_used_up_by_the_next_attack_roll():
    game, content = fighting({"tansy-tumbletoe": "L23", "nina": "B2"}, "tansy-tumbletoe")
    game.fight.vex["tansy-tumbletoe"] = ["nib", True]
    game.difficulty = "standard"  # Nib's own AC 12
    blow = resolve(game, content, "tansy-tumbletoe", "nib", "shortsword", Dice(2, 3))
    assert blow["adv"] and blow["roll"]["rolls"] == [2, 3] and not blow["hit"]
    assert "tansy-tumbletoe" not in game.fight.vex


def test_sap_gives_the_target_disadvantage_on_its_next_attack_until_the_attackers_next_turn():
    game, content = fighting({"vex-brimbuckle": "L23", "nina": "B2"}, "vex-brimbuckle")
    game.figures["nib"].hp = 30
    resolve(game, content, "vex-brimbuckle", "nib", "longsword", Dice(15, 4, 4))
    assert game.fight.sapped == {"nib": "vex-brimbuckle"}
    game.fight = Fight(order=["nib", "vex-brimbuckle", "nina", "gorp"], move_left=6, sapped={"nib": "vex-brimbuckle"})
    claws = resolve(game, content, "nib", "vex-brimbuckle", "claws", Dice(18))  # pack tactics and Sap: one die
    assert claws["adv"] and claws["dis"] and claws["roll"]["rolls"] == [18]
    assert "Sapped: disadvantage" in claws["notes"] and game.fight.sapped == {}


def test_sap_lapses_at_the_start_of_the_attackers_next_turn():
    game, _ = fighting({"vex-brimbuckle": "L23", "nina": "B2"}, "vex-brimbuckle")
    game.fight = Fight(order=["nib", "vex-brimbuckle", "nina", "gorp"], move_left=6, sapped={"nib": "vex-brimbuckle"})
    fight.end_turn(game)
    assert game.fight.current == "vex-brimbuckle" and game.fight.sapped == {}


def test_slow_takes_two_squares_from_the_targets_next_turn():
    game, content = fighting({"krug-fernhollow": "L23", "nina": "B2"}, "krug-fernhollow")
    game.figures["gorp"].hp = 30
    game.fight.order = ["krug-fernhollow", "gorp", "nina", "nib"]
    krug = game.figures["krug-fernhollow"]
    krug.pack.append(krug.holds.pop("right"))  # both hands free for the longbow
    refresh(game, content, krug)
    blow = resolve(game, content, "krug-fernhollow", "gorp", "longbow", Dice(15, 15, 4, 4))  # Nib beside: disadvantage
    assert blow["hit"] and game.fight.slowed == {"gorp": "krug-fernhollow"}
    fight.end_turn(game)
    assert game.fight.current == "gorp" and game.fight.move_left == game.figures["gorp"].speed - 2


def test_push_moves_the_target_two_squares_straight_away():
    game, content = fighting({"dottie-ironmuffin": "L23", "nina": "B2"}, "dottie-ironmuffin")
    path = masteries._push(game, content, game.figures["dottie-ironmuffin"], game.figures["nib"])
    assert path[0] == (10, 22) and game.figures["nib"].cell == path[-1] and len(path) == 3
    assert path[-1] == (8, 22)


def test_a_mastery_of_a_weapon_the_hero_did_not_pick_does_nothing():
    game, content = fighting({"dottie-ironmuffin": "L23", "nina": "B2"}, "dottie-ironmuffin")
    spear = Attack(id="spear", name="spear", to_hit=5, damage="1d6+3")
    assert masteries.mastery_of(game, content, game.figures["dottie-ironmuffin"], spear) is None
    flail = Attack(id="flail", name="flail", to_hit=5, damage="1d8+3")
    assert masteries.mastery_of(game, content, game.figures["dottie-ironmuffin"], flail) == "sap"
