"""A throw that readied the thrown weapon from the pack puts back what it stowed (docs/action-panel.md section 5.5):
right after the weapon leaves the hand, inside the same attack, the stowed things come back into their hands, so
the hero's main weapon stays the default blow. A weapon thrown from the hand stows nothing and brings nothing back.
Real content: Roman (staff in hand, two daggers in the pack) and Dottie (greatsword in hand, javelins in the pack),
three squares from Nib in Well Lane."""

import random

from game.rules.armed import attacks_of
from game.rules.attack import resolve
from game.state.model import Fight, Held
from tests.table.real_world import kinds_of, real_content, real_game, real_stage


def fighting(hero: str):
    game = real_game({hero: "K20", "nina": "J23"})  # Nib is at K23: three squares off
    game.fight = Fight(order=[hero, "nib"], move_left=7)
    nib = game.figures["nib"]
    nib.hp = nib.max_hp = 99  # standing for every throw
    return game, real_content()


def next_turn(game) -> None:
    game.fight.action_used = False
    game.fight.bonus_used = False
    game.fight.once = []


def entries(game, content, hero: str) -> list[str]:
    return [a.id for a in attacks_of(game.figures[hero], content) if not a.spell]


def test_roman_throws_a_dagger_and_holds_the_staff_again():
    game, content = fighting("roman")
    told = []
    found = resolve(game, content, "roman", "nib", "dagger-thrown", random.Random(3), told.append)
    assert isinstance(found, dict), found
    kinds = [event[0] for event in told]
    assert kinds[0] == "draw" and kinds[-2:] == ["thrown", "back"] and told[-1][2] == ("quarterstaff",)
    roman = game.figures["roman"]
    assert roman.holds == {"right": Held("quarterstaff")}
    assert [h.item for h in roman.pack] == ["dagger"]
    assert entries(game, content, "roman")[0] == "quarterstaff"  # the default blow


def test_two_throws_then_the_default_blow_is_the_staff():
    game, content = fighting("roman")
    resolve(game, content, "roman", "nib", "dagger-thrown", random.Random(3))
    next_turn(game)
    resolve(game, content, "roman", "nib", "dagger-thrown", random.Random(4))
    roman = game.figures["roman"]
    assert roman.holds == {"right": Held("quarterstaff")} and roman.pack == []
    assert "dagger-thrown" not in entries(game, content, "roman")
    assert entries(game, content, "roman")[0] == "quarterstaff"
    assert [g.item for g in game.ground].count("dagger") == 2


def test_dottie_throws_a_javelin_and_holds_the_greatsword_again():
    game, content = fighting("dottie-ironmuffin")
    found = resolve(game, content, "dottie-ironmuffin", "nib", "javelin-thrown", random.Random(3))
    assert isinstance(found, dict), found
    dottie = game.figures["dottie-ironmuffin"]
    assert dottie.holds == {"right": Held("greatsword")}
    assert entries(game, content, "dottie-ironmuffin")[0] == "greatsword"


def test_a_weapon_thrown_from_the_hand_brings_nothing_back():
    game, content = fighting("nina")
    told = []
    resolve(game, content, "nina", "nib", "dagger-thrown", random.Random(3), told.append)
    assert "back" not in [event[0] for event in told]
    assert game.figures["nina"].holds == {}


def test_the_stage_shows_the_staff_back_in_hand_after_the_dagger_lands():
    stage = real_stage(random.Random(3), {"roman": "K20", "nina": "J23"})
    stage.attack("roman", "nib", "dagger-thrown")
    events = stage.take()
    kinds = kinds_of(events)
    landed = next(i for i, e in enumerate(events) if e.get("cue") == "drop" and e.get("thrown"))
    back = events[landed + 1]
    assert kinds.index("equip") < kinds.index("roll")
    assert back["cue"] == "equip" and back["who"] == "roman"
    assert back["text"] == "Roman takes the quarterstaff back in hand."
    roman = next(f for f in back["state"]["figures"] if f["id"] == "roman")
    assert roman["holds"]["right"]["item"] == "quarterstaff"
    thrown_state = next(f for f in events[landed]["state"]["figures"] if f["id"] == "roman")
    assert thrown_state["holds"] == {}  # the drop shows only the dagger leaving the hand
