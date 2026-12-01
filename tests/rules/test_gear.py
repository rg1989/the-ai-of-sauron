"""Switching what a hero holds and wears (docs/heroes.md section 3): equip from the pack into a slot, stow into the
pack, and the price in a fight (one weapon drawn or stowed a turn is free, a second needs the action; a shield takes
the action; body armour is refused). The numbers follow at once (AC, attacks)."""

from game.rules import gear
from game.state.model import Fight, Held
from tests.table.real_world import real_content, real_game


def board(heroes=None):
    return real_game(heroes or {"roman": "L23", "nina": "J23"}), real_content()


def test_equip_draws_from_the_pack_and_the_numbers_follow():
    game, content = board()
    roman = game.figures["roman"]
    done = gear.equip(game, content, roman, "dagger", "left")
    assert done["slot"] == "left" and done["stowed"] == []
    assert roman.holds["left"] == Held("dagger") and roman.pack == [Held("dagger")]  # the second of the kit's two
    staff = next(a for a in roman.attacks if a.id == "quarterstaff")
    assert staff.damage == "1d6-1"  # the other hand holds the dagger now
    assert done["text"] == "Roman draws the dagger."


def test_what_was_in_the_slot_goes_to_the_pack():
    game, content = board()
    roman = game.figures["roman"]
    gear.equip(game, content, roman, "dagger", "right")
    assert roman.holds == {"right": Held("dagger")}
    assert [h.item for h in roman.pack] == ["dagger", "quarterstaff"]


def test_a_two_handed_weapon_empties_the_other_hand():
    game, content = board({"dottie-ironmuffin": "L23", "nina": "J23"})
    dottie = game.figures["dottie-ironmuffin"]
    gear.equip(game, content, dottie, "flail", "left")
    gear.stow(game, content, dottie, "right")
    done = gear.equip(game, content, dottie, "shortbow", "right")
    assert done["stowed"] == ["flail"]
    assert dottie.holds == {"right": Held("shortbow")}


def test_armour_goes_on_the_body_and_sets_the_ac():
    game, content = board()
    nina = game.figures["nina"]
    assert nina.ac == 13
    gear.stow(game, content, nina, "body")
    assert nina.ac == 12 and [h.item for h in nina.pack] == ["dagger", "leather-armor"]
    gear.equip(game, content, nina, "leather-armor")
    assert nina.wears["body"] == Held("leather-armor") and nina.ac == 13


def test_a_thing_goes_only_where_it_fits():
    game, content = board()
    nina = game.figures["nina"]
    gear.stow(game, content, nina, "body")
    assert gear.equip(game, content, nina, "leather-armor", "right") == "The leather armor cannot go in the right hand."
    assert gear.equip(game, content, nina, "dagger", "body") == "The dagger cannot go in the body."
    assert gear.equip(game, content, nina, "shield") == "Nina has no shield in the pack."


def test_the_slots_an_item_may_go_to_now():
    content = real_content()
    assert gear.slots_for(content, "dagger", False) == ["right", "left"]
    assert gear.slots_for(content, "chain-mail", False) == ["body"]
    assert gear.slots_for(content, "chain-mail", True) == []


def test_in_a_fight_one_weapon_a_turn_is_free_and_a_second_takes_the_action():
    game, content = board()
    roman = game.figures["roman"]
    game.fight = Fight(order=["roman", "nib"], move_left=7)
    gear.stow(game, content, roman, "right")
    assert game.fight.handled and not game.fight.action_used
    gear.equip(game, content, roman, "dagger")
    assert game.fight.action_used
    assert gear.equip(game, content, roman, "quarterstaff", "left") == (
        "Roman has drawn or stowed a thing this turn already, and the action is spent."
    )


def test_in_a_fight_a_shield_takes_the_action_and_armour_is_refused():
    game, content = board({"sister-marigold-sunbeam": "L23", "nina": "J23"})
    cleric = game.figures["sister-marigold-sunbeam"]
    game.fight = Fight(order=["sister-marigold-sunbeam", "nib"], move_left=6)
    assert gear.stow(game, content, cleric, "body") == "Armour takes minutes to change: not in a fight."
    gear.stow(game, content, cleric, "left")
    assert game.fight.action_used and not game.fight.handled
    assert cleric.ac == 13


def test_stow_by_item_and_an_empty_slot():
    game, content = board()
    roman = game.figures["roman"]
    assert gear.stow(game, content, roman, "left") == "Roman holds nothing in the left hand."
    done = gear.stow(game, content, roman, "quarterstaff")
    assert done["text"] == "Roman puts the quarterstaff away." and "right" not in roman.holds


def test_equip_moves_a_held_thing_to_the_other_hand():
    game, content = board()
    nina = game.figures["nina"]
    done = gear.equip(game, content, nina, "dagger", "left")
    assert nina.holds == {"left": Held("dagger", "dagger-bard")} and done["stowed"] == []
    assert gear.equip(game, content, nina, "dagger", "left") == "Nina has the dagger there already."
