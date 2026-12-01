"""The opening blow by the book (docs/sight-and-sneak.md section 3, SRD 5.2.1): a hero's attack with an attack roll
on a foe whose watch has not noticed the party, from a square where that foe does not notice the hero, has
advantage ("Unseen: advantage"), and the foes of that watch roll initiative with disadvantage (surprised).
Real content: Nib (K23) faces north up Well Lane; Gorp (M24) is turned east here, out of the way.

Initiative dice come first: Roman, Nina, then Nib and Gorp (two dice each when surprised).
"""

from tests.rules.boards import Dice
from tests.table.real_world import kinds_of, real_stage

BEHIND_NIB = {"roman": "K24", "nina": "B2"}  # Roman right behind Nib's back
SURPRISED = (10, 5, 4, 6, 3, 7)  # Roman 11, Nina 7, Nib min(4, 6), Gorp min(3, 7)
PLAIN = (10, 5, 5, 5)


def stage_of(dice, heroes=BEHIND_NIB, sneaking=True):
    stage = real_stage(Dice(*dice), heroes)
    stage.game.figures["gorp"].facing = 90
    stage.game.figures["roman"].sneaking = sneaking
    return stage


def test_a_sneaking_hero_behind_an_unaware_foe_strikes_with_advantage_and_surprises_the_watch():
    stage = stage_of((*SURPRISED, 3, 15, 5))
    stage.attack("roman", "nib", "quarterstaff")
    events = stage.take()
    assert kinds_of(events) == ["turn", "roll", "attack", "hit", "drop"]
    turn, roll = events[0], events[1]
    assert turn["who"] == "roman"
    assert turn["notes"] == [
        "Nib: surprised, initiative with disadvantage",
        "Gorp: surprised, initiative with disadvantage",
    ]
    assert stage.game.fight.inits["nib"] == 4 + stage.game.figures["nib"].init
    assert roll["dice"] == [3, 15] and roll["ok"] is True
    assert roll["notes"][0] == "Unseen: advantage"


def test_the_fight_ends_the_sneaking_and_the_advantage_is_for_the_opening_blow_only():
    stage = stage_of((*SURPRISED, 3, 15, 5))
    stage.attack("roman", "nib", "quarterstaff")
    assert stage.game.figures["roman"].sneaking is False
    assert stage.game.fight.unseen == {}


def test_a_hero_walking_normally_is_heard_behind_the_foe_and_opens_as_today():
    stage = stage_of((*PLAIN, 15, 5), sneaking=False)
    stage.attack("roman", "nib", "quarterstaff")
    turn, roll = stage.take()[:2]
    assert "notes" not in turn and roll["dice"] == [15]
    assert "Unseen: advantage" not in roll.get("notes", [])


def test_a_foe_that_looks_at_the_hero_gets_no_surprise():
    stage = stage_of((*PLAIN, 15, 5))
    stage.game.figures["nib"].facing = 180
    stage.attack("roman", "nib", "quarterstaff")
    assert stage.take()[1]["dice"] == [15]


def test_a_watch_that_noticed_the_party_already_is_not_surprised():
    stage = stage_of((*PLAIN, 15, 5))
    stage.game.noticed.append("pie-thieves")
    stage.attack("roman", "nib", "quarterstaff")
    assert stage.take()[1]["dice"] == [15]


def test_a_spell_attack_from_an_unnoticed_square_has_advantage_too():
    """Roman 3 squares behind Nib and 2 aside (past the old well), walking normally: out of earshot and cone."""
    stage = stage_of((*SURPRISED, 3, 15, 6), heroes={"roman": "M26", "nina": "B2"}, sneaking=False)
    stage.attack("roman", "nib", "fire-bolt")
    roll = next(e for e in stage.take() if e["kind"] == "roll")
    assert roll["dice"] == [3, 15] and roll["notes"][0] == "Unseen: advantage"
