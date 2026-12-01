"""A hero's own look of a thing (the bard's dagger, the cleric's shield: docs/weapons.md section 1) is written on its
file's entries and kept through every change of hands: the pack, equip, stow, drop, pick up, a throw."""

import random

from game.rules import gear, items
from game.rules.attack import resolve
from game.state.model import Fight, Held
from tests.table.real_world import real_content, real_game

BARD = Held("dagger", "dagger-bard")


class Dice(random.Random):
    def __init__(self, *rolls):
        super().__init__(0)
        self.rolls = list(rolls)

    def randint(self, a, b):
        return self.rolls.pop(0)


def test_the_bards_daggers_are_her_own_in_the_hand_and_in_the_pack():
    for bard in ("nina", "rue-cinderwhistle"):
        hero = real_game({bard: "J23"}).figures[bard]
        assert hero.holds["right"] == BARD
        assert [h for h in hero.pack if h.item == "dagger"] == [BARD]  # the kit's two: one held, one packed


def test_the_clerics_shield_is_her_own_and_the_paladins_is_the_items_default():
    game = real_game({"sister-marigold-sunbeam": "J23", "vex-brimbuckle": "L23"})
    assert game.figures["sister-marigold-sunbeam"].holds["left"] == Held("shield", "shield-cleric")
    assert game.figures["vex-brimbuckle"].holds["left"] == Held("shield")
    assert real_content().items["shield"]["skin"] == "shield-paladin"


def test_stow_equip_drop_and_pick_up_keep_the_skin():
    game, content = real_game({"nina": "J23"}), real_content()
    nina = game.figures["nina"]
    gear.stow(game, content, nina, "right")
    assert nina.pack.count(BARD) == 2
    gear.equip(game, content, nina, "dagger", "right")
    assert nina.holds["right"] == BARD
    lying = items.drop(game, "nina", "right")
    assert lying.skin == "dagger-bard"
    items.pick_up(game, "nina", lying.id)
    assert nina.holds["right"] == BARD


def test_a_thrown_dagger_lies_by_the_target_with_its_skin():
    game, content = real_game({"nina": "K20"}), real_content()  # Nib is at K23: three squares off
    game.fight = Fight(order=["nina", "nib"], move_left=7)
    told = []
    resolve(game, content, "nina", "nib", "dagger-thrown", Dice(15, 3), told.append)
    gid = next(event[1] for event in told if event[0] == "thrown")
    assert next(g for g in game.ground if g.id == gid).skin == "dagger-bard"
