"""A weapon from the pack is readied at the attack (the held one stowed: docs/action-panel.md section 5.5), a thrown
weapon lies where it lands, and armour a hero is not trained in costs what the book says (docs/heroes.md sections 1
and 3; SRD 5.2.1)."""

import random

from game.rules.attack import resolve
from game.rules.sheets import refresh
from game.state.model import Fight, Held
from tests.table.real_world import real_content, real_game


class Dice(random.Random):
    """Plays the given numbers back as die rolls."""

    def __init__(self, *rolls):
        super().__init__(0)
        self.rolls = list(rolls)

    def randint(self, a, b):
        return self.rolls.pop(0)


def fight_board(heroes=None):
    game = real_game(heroes or {"roman": "L23", "nina": "J23"})
    first = next(iter(heroes or {"roman": 0}))
    game.fight = Fight(order=[first, "nib"], move_left=7)
    return game, real_content()


def test_a_pack_dagger_is_drawn_and_thrown_and_lies_by_the_target():
    game, content = fight_board({"roman": "K20", "nina": "J23"})  # Nib is at K23: three squares off
    told = []
    found = resolve(game, content, "roman", "nib", "dagger-thrown", Dice(15, 3), told.append)
    assert isinstance(found, dict) and found["hit"]
    kinds = [event[0] for event in told]
    assert kinds[0] == "draw" and kinds[-2:] == ["thrown", "back"]
    roman = game.figures["roman"]
    assert [h.item for h in roman.pack] == ["dagger"]  # 1 of 2 left
    assert roman.holds == {"right": Held("quarterstaff")}  # the staff stowed for the throw is back in the hand
    gid = next(event[1] for event in told if event[0] == "thrown")
    lying = next(g for g in game.ground if g.id == gid)
    assert lying.item == "dagger" and lying.cell == game.figures["nib"].cell
    assert "dagger-thrown" in [a.id for a in roman.attacks]  # the second dagger of the kit is still to throw


def test_a_pack_weapon_drawn_for_a_blow_stays_in_the_hand():
    game, content = fight_board({"roman": "L23", "nina": "J23"})
    roman = game.figures["roman"]
    del roman.holds["right"]
    roman.pack.append(Held("quarterstaff"))
    refresh(game, content, roman)
    resolve(game, content, "roman", "nib", "dagger", Dice(15, 3))
    assert roman.holds["right"] == Held("dagger")


def test_untrained_armour_gives_disadvantage_on_a_weapon_attack_and_no_spells():
    game, content = fight_board({"roman": "L23", "nina": "J23"})
    roman = game.figures["roman"]
    roman.wears["body"] = Held("leather-armor")
    refresh(game, content, roman)
    found = resolve(game, content, "roman", "nib", "quarterstaff", Dice(15, 3, 3))
    assert found["dis"] is True and found["roll"]["rolls"] == [15, 3]
    game.fight.action_used = False
    refused = resolve(game, content, "roman", "nib", "fire-bolt", Dice(15, 3))
    assert refused == "Roman is not trained in the leather armor: no spells while wearing it."
