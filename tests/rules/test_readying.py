"""The weapon in the hand follows the attack (docs/action-panel.md section 5.5): a hero's weapon attack with a weapon
from the pack readies it. The held things go into the pack and the weapon into the right hand; a shield stays on the
arm; a two-handed weapon with a shield on is refused; a Light weapon beside a held Light weapon goes into the free
hand; a weapon already in a hand and a Punch change nothing. Real content: Roman (staff in the right hand, two
daggers in the pack) beside Nib in Well Lane."""

import random

from game.rules.attack import resolve
from game.rules.readying import Ready, plan
from game.rules.sheets import refresh
from game.state.model import Fight, Held
from tests.table.real_world import real_content, real_game, real_stage


class Dice(random.Random):
    """Plays the given numbers back as die rolls."""

    def __init__(self, *rolls):
        super().__init__(0)
        self.rolls = list(rolls)

    def randint(self, a, b):
        return self.rolls.pop(0)


def fighting():
    game = real_game({"roman": "L23", "nina": "J23"})
    game.fight = Fight(order=["roman", "nib"], move_left=7)
    return game, real_content()


def holding(game, content, holds: dict, pack: list):
    roman = game.figures["roman"]
    roman.holds = {hand: Held(item) for hand, item in holds.items()}
    roman.pack = [Held(item) for item in pack]
    refresh(game, content, roman)
    return roman


def test_a_one_handed_weapon_goes_into_the_right_hand_and_the_held_things_are_stowed():
    content = real_content()
    assert plan({}, content, "dagger") == Ready("right", ())
    assert plan({"right": Held("quarterstaff")}, content, "dagger") == Ready("right", ("right",))
    both = {"right": Held("quarterstaff"), "left": Held("pie")}
    assert plan(both, content, "longsword") == Ready("right", ("right", "left"))


def test_a_shield_stays_on_the_arm():
    content = real_content()
    assert plan({"right": Held("mace"), "left": Held("shield")}, content, "dagger") == Ready("right", ("right",))
    assert plan({"right": Held("shield")}, content, "longsword") == Ready("left", ())
    assert plan({"left": Held("shield")}, content, "greataxe") is None


def test_a_two_handed_weapon_takes_both_hands():
    content = real_content()
    assert plan({"right": Held("dagger"), "left": Held("pie")}, content, "greatsword") == Ready(
        "right", ("right", "left")
    )


def test_a_light_weapon_beside_a_held_light_weapon_goes_into_the_free_hand():
    content = real_content()
    assert plan({"right": Held("dagger")}, content, "handaxe") == Ready("left", ())
    assert plan({"left": Held("scimitar")}, content, "dagger") == Ready("right", ())
    assert plan({"right": Held("dagger")}, content, "longsword") == Ready("right", ("right",))


def test_a_weapon_already_in_a_hand_changes_nothing():
    content = real_content()
    assert plan({"left": Held("dagger"), "right": Held("pie")}, content, "dagger") == Ready("left", ())


def test_a_dagger_attack_readies_the_dagger_and_stows_the_staff():
    game, content = fighting()
    told = []
    found = resolve(game, content, "roman", "nib", "dagger", Dice(15, 3), told.append)
    assert isinstance(found, dict)
    assert told[0] == ("draw", "roman")
    roman = game.figures["roman"]
    assert roman.holds == {"right": Held("dagger")}
    assert sorted(h.item for h in roman.pack) == ["dagger", "quarterstaff"]


def test_a_blow_with_the_held_weapon_and_a_punch_change_nothing():
    game, content = fighting()
    told = []
    resolve(game, content, "roman", "nib", "quarterstaff", Dice(15, 3), told.append)
    game.fight.action_used = False
    resolve(game, content, "roman", "nib", "unarmed-strike", Dice(15), told.append)
    assert "draw" not in [event[0] for event in told]
    assert game.figures["roman"].holds == {"right": Held("quarterstaff")}


def test_a_thing_that_is_no_weapon_is_stowed_like_one():
    game, content = fighting()
    holding(game, content, {"right": "quarterstaff", "left": "pie"}, ["dagger"])
    resolve(game, content, "roman", "nib", "dagger", Dice(15, 3))
    roman = game.figures["roman"]
    assert roman.holds == {"right": Held("dagger")}
    assert sorted(h.item for h in roman.pack) == ["pie", "quarterstaff"]


def test_two_light_weapons_stay_together_and_the_off_hand_attack_still_works():
    game, content = fighting()
    holding(game, content, {"right": "dagger"}, ["handaxe"])
    resolve(game, content, "roman", "nib", "handaxe", Dice(15, 3))
    roman = game.figures["roman"]
    assert roman.holds == {"right": Held("dagger"), "left": Held("handaxe")}
    assert {"dagger-offhand", "handaxe-offhand"} <= {a.id for a in roman.attacks}


def test_a_two_handed_weapon_with_a_shield_on_is_refused_and_changes_nothing():
    game, content = fighting()
    roman = holding(game, content, {"right": "mace", "left": "shield"}, ["greataxe"])
    assert "greataxe" not in [a.id for a in roman.attacks]
    refused = resolve(game, content, "roman", "nib", "greataxe", Dice(15, 3))
    assert refused == "Roman needs both hands free to draw the greataxe."
    assert roman.holds == {"right": Held("mace"), "left": Held("shield")}


def test_a_pack_weapon_is_offered_with_its_numbers_after_readying():
    game, content = fighting()
    roman = holding(game, content, {"right": "dagger", "left": "pie"}, ["quarterstaff"])
    staff = next(a for a in roman.attacks if a.id == "quarterstaff")
    assert staff.damage == "1d8-1"  # alone in the hands: the versatile die
    roman = holding(game, content, {"right": "mace", "left": "shield"}, ["longsword"])
    sword = next(a for a in roman.attacks if a.id == "longsword")
    assert sword.damage == "1d8-1"  # the shield stays: one hand


def test_a_held_two_handed_weapon_puts_away_the_thing_in_the_other_hand():
    """A greatsword held beside a pie is offered as a two-handed blow: the pie is stowed as part of the attack."""
    content = real_content()
    beside_pie = {"right": Held("greatsword"), "left": Held("pie")}
    assert plan(beside_pie, content, "greatsword") == Ready("right", ("left",))
    assert plan({"right": Held("greatsword"), "left": Held("shield")}, content, "greatsword") is None
    game, content = fighting()
    roman = holding(game, content, {"right": "greatsword", "left": "pie"}, ["dagger"])
    sword = next(a for a in roman.attacks if a.id == "greatsword")
    assert sword.damage == "2d6-1"
    told = []
    found = resolve(game, content, "roman", "nib", "greatsword", Dice(15, 3, 3), told.append)
    assert isinstance(found, dict), found
    assert told[0] == ("grip", "roman")
    assert roman.holds == {"right": Held("greatsword")}
    assert sorted(h.item for h in roman.pack) == ["dagger", "pie"]


def test_the_stage_shows_the_two_handed_grip_before_the_roll():
    stage = real_stage(random.Random(3), {"roman": "L23", "nina": "J23"})
    stage.game.fight = Fight(order=["roman", "nib"], move_left=7)
    holding(stage.game, stage.content, {"right": "greatsword", "left": "pie"}, [])
    stage.attack("roman", "nib", "greatsword")
    events = stage.take()
    assert events[0]["cue"] == "equip" and events[0]["text"] == "Roman takes the greatsword in both hands."
    assert events[1]["kind"] == "roll"


def test_the_stowed_things_go_to_the_front_of_the_pack_in_hand_order():
    """The weapon stowed last is the first pack weapon offered (the staff after a dagger stab, not the longsword)."""
    game, content = fighting()
    roman = holding(game, content, {"right": "quarterstaff", "left": "pie"}, ["longsword", "dagger"])
    resolve(game, content, "roman", "nib", "dagger", Dice(15, 3))
    assert [h.item for h in roman.pack] == ["quarterstaff", "pie", "longsword"]
    pack_weapons = [a.id for a in roman.attacks if not a.spell and a.id not in ("dagger", "dagger-thrown")]
    assert pack_weapons[0] == "quarterstaff"


def test_a_skin_survives_stow_and_draw():
    game, content = fighting()
    roman = game.figures["roman"]
    roman.holds = {"right": Held("dagger", "dagger-bard")}
    roman.pack = [Held("quarterstaff", "staff-wizard")]
    refresh(game, content, roman)
    resolve(game, content, "roman", "nib", "quarterstaff", Dice(15, 3))
    assert roman.holds == {"right": Held("quarterstaff", "staff-wizard")}
    assert roman.pack == [Held("dagger", "dagger-bard")]
    game.fight.action_used = False
    resolve(game, content, "roman", "nib", "dagger", Dice(15, 3))
    assert roman.holds == {"right": Held("dagger", "dagger-bard")}
    assert roman.pack == [Held("quarterstaff", "staff-wizard")]
