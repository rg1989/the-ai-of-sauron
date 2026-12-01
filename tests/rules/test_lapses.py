"""What lasts "until the start (or end) of the setter's next turn" ends at that point of the initiative order even
when the setter is down or gone and its turn is passed over (SRD 5.2.1: Slow, Sap, Guiding Bolt, Ray of Frost).
Ray of Frost and the Slow mastery add up (the 10-foot cap is for weapons with Slow only). Real content, Well Lane."""

from game.rules import fight
from game.state.model import Fight
from tests.table.real_world import real_game


def _down(game, hero):
    game.figures[hero].hp = 0
    game.figures[hero].down = True


def test_slow_and_sap_of_a_hero_who_is_down_end_at_its_place_in_the_order():
    game = real_game({"dottie-ironmuffin": "L22", "nina": "B2"})
    game.fight = Fight(order=["dottie-ironmuffin", "nina", "nib", "gorp"], move_left=6)
    game.fight.slowed["nib"] = "dottie-ironmuffin"
    game.fight.sapped["gorp"] = "dottie-ironmuffin"
    _down(game, "dottie-ironmuffin")
    fight.end_turn(game)  # nina
    fight.end_turn(game)  # nib, still slowed this round
    assert game.fight.move_left == game.figures["nib"].speed - 2
    fight.end_turn(game)  # gorp
    fight.end_turn(game)  # dottie is passed over: what she set ends there; nina again
    assert game.fight.current == "nina" and game.fight.slowed == {} and game.fight.sapped == {}


def test_guiding_bolt_of_a_cleric_who_is_down_ends_after_her_passed_over_turn():
    game = real_game({"sister-marigold-sunbeam": "L22", "nina": "B2"})
    game.fight = Fight(order=["sister-marigold-sunbeam", "nina", "nib", "gorp"], move_left=6)
    game.figures["nib"].effects = [{"spell": "guiding-bolt", "kind": "guided", "by": "sister-marigold-sunbeam"}]
    _down(game, "sister-marigold-sunbeam")
    for _ in range(4):
        fight.end_turn(game)
    assert game.fight.current == "nina" and game.figures["nib"].effects == []


def test_ray_of_frost_and_a_slow_weapon_take_four_squares_together():
    game = real_game({"dottie-ironmuffin": "L22", "roman": "B2"})
    game.fight = Fight(order=["gorp", "nib", "roman", "dottie-ironmuffin"], move_left=6)
    game.fight.slowed["nib"] = "dottie-ironmuffin"
    game.fight.frosted["nib"] = "roman"
    fight.end_turn(game)  # nib
    assert game.fight.current == "nib" and game.fight.move_left == game.figures["nib"].speed - 4
