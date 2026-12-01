"""The stagehand's attack (docs/integration.md section 2): the events of one blow, in the order the screens play
them, each with the board as it was at that moment. Real content: Roman and Nina beside Nib and Gorp in Well Lane.

Initiative dice come first when a blow starts the fight: Roman, Nina (by seat), then Nib and Gorp.
"""

import pytest

from game.state.model import Attack
from game.table.refusal import Refused
from tests.rules.boards import Dice
from tests.table.real_world import ids_in, kinds_of, real_stage

ROMAN_FIRST = (10, 5, 5, 5)  # initiative: Roman 11, Nina 7, Nib 7, Gorp 7 (Roman opens anyway)
MISSILE = Attack(
    id="magic-missile", name="magic missile", to_hit=0, damage="3d4+3", range=24, kind="spell", use="spell",
    roll="auto", uses=2,
)  # fmt: skip
WORD = Attack(
    id="healing-word", name="healing word", to_hit=0, damage="2d4+3", range=12, kind="spell", use="spell",
    roll="heal", uses=2,
)  # fmt: skip


def nib_of(event: dict) -> dict | None:
    return next((f for f in event["state"]["figures"] if f["id"] == "nib"), None)


def test_a_blow_outside_a_fight_starts_it_rolls_hits_and_knocks_a_pie_loose():
    stage = real_stage(Dice(*ROMAN_FIRST, 15, 5))
    stage.attack("roman", "nib", "quarterstaff")
    events = stage.take()
    assert kinds_of(events) == ["turn", "roll", "attack", "hit", "drop"]
    turn, roll, blow, hit, drop = events
    assert turn["who"] == "roman" and set(turn["state"]["fight"]["order"]) == {"roman", "nina", "nib", "gorp"}
    assert roll["label"] == "Roman attacks Nib" and roll["dice"] == [15] and roll["total"] == 16
    assert roll["against"] == "AC 7" and roll["ok"] is True and roll["damage"] == 4
    assert blow == {"kind": "cue", "cue": "attack", "who": "roman", "target": "nib", "use": "staff"}
    assert hit["who"] == "nib" and hit["by"] == "roman" and hit["use"] == "staff"
    assert nib_of(hit)["hp"] == 1 and len(nib_of(hit)["holds"]) == 2
    assert drop["item"] == "g1" and list(nib_of(drop)["holds"]) == ["left"]
    assert drop["state"]["ground"][0]["cell"] == [10, 22]


def test_a_miss_is_a_miss_cue_and_nothing_drops():
    stage = real_stage(Dice(*ROMAN_FIRST, 2))
    stage.attack("roman", "nib", "quarterstaff")
    assert kinds_of(stage.take()) == ["turn", "roll", "attack", "miss"]


def test_a_creature_beaten_to_nothing_drops_everything_and_bursts():
    stage = real_stage(Dice(*ROMAN_FIRST, 20, 8, 8))
    stage.attack("roman", "nib", "quarterstaff")
    events = stage.take()
    assert kinds_of(events) == ["turn", "roll", "attack", "hit", "drop", "drop", "burst"]
    assert "nib" in ids_in(events[3]) and "nib" in ids_in(events[5])
    assert "nib" not in ids_in(events[6])
    assert stage.game.pages == ["kobold"]


def test_a_far_blow_closes_in_first():
    # Roman in Nib's cone (Nib faces north, docs/sight-and-sneak.md): an ordinary opening, no surprise
    stage = real_stage(Dice(*ROMAN_FIRST, 15, 5), heroes={"roman": "H23", "nina": "F24"})
    stage.attack("roman", "nib", "quarterstaff")
    assert kinds_of(stage.take()) == ["turn", "walk", "roll", "attack", "hit", "drop"]


def test_a_refused_blow_leaves_no_fight_and_no_events():
    # far up the lane Nib does not notice Roman: the fight his blow opens surprises the thieves (two dice each)
    stage = real_stage(Dice(10, 5, 5, 5, 5, 5), heroes={"roman": "J12", "nina": "K12"})
    with pytest.raises(Refused, match="too far"):
        stage.attack("roman", "nib", "quarterstaff")
    assert stage.game.fight is None and stage.take() == []


def test_a_friend_is_not_attacked():
    stage = real_stage()
    with pytest.raises(Refused, match="Folio is on Roman's side."):
        stage.attack("roman", "folio")


def test_a_hero_beaten_to_nothing_goes_down():
    stage = real_stage(Dice(1, 1, 20, 1, 15, 15, 1))  # pack tactics: two d20s
    stage.start_fight(["nib", "gorp"])
    assert stage.game.fight.current == "nib"
    stage.game.figures["roman"].hp = 1  # the claws roll their least
    stage.attack("nib", "roman", "claws")
    events = stage.take()
    assert kinds_of(events)[-2:] == ["hit", "down"]
    assert events[-1]["kind"] == "cue" and events[-1]["who"] == "roman"  # the board plays the fall
    assert stage.game.figures["roman"].down is True


def test_magic_missile_always_hits_and_its_roll_is_the_damage():
    stage = real_stage(Dice(*ROMAN_FIRST, 1, 1, 1))
    stage.game.figures["roman"].attacks.append(MISSILE)
    stage.attack("roman", "gorp", "magic-missile")
    roll = stage.take()[1]
    assert roll["what"] == "damage" and roll["dice"] == [1, 1, 1] and roll["total"] == 6
    assert roll["label"] == "Roman's magic missile strikes Gorp" and roll["slot"] == 1
    assert stage.game.sheets["roman"]["spent"]["slots"] == {"1": 1}  # the sheet's spell, with a level 1 slot


def test_healing_word_is_a_heal_event_and_starts_no_fight():
    stage = real_stage(Dice(2, 2))
    stage.game.figures["nina"].attacks.append(WORD)
    stage.game.figures["roman"].hp = 1
    stage.attack("nina", "roman", "healing-word")
    events = stage.take()
    assert kinds_of(events) == ["roll", "attack", "heal"]
    heal = events[2]
    assert heal["kind"] == "cue" and heal["cue"] == "heal"
    assert heal["who"] == "roman" and heal["by"] == "nina" and heal["amount"] == 7
    assert heal["use"] == "spell" and heal["rose"] is False
    assert next(f for f in heal["state"]["figures"] if f["id"] == "roman")["hp"] == 8
    assert stage.game.fight is None


def test_a_downed_hero_healed_rises_and_the_heal_cue_says_so():
    stage = real_stage(Dice(2, 2))
    stage.game.figures["nina"].attacks.append(WORD)
    roman = stage.game.figures["roman"]
    roman.hp, roman.down = 0, True
    stage.attack("nina", "roman", "healing-word")
    heal = stage.take()[-1]
    assert heal["cue"] == "heal" and heal["rose"] is True and heal["amount"] == 7
    assert roman.down is False and roman.hp == 7


def test_a_hit_cue_carries_its_damage_for_the_number_over_the_head():
    stage = real_stage(Dice(*ROMAN_FIRST, 15, 5))
    stage.attack("roman", "nib", "quarterstaff")
    hit = next(e for e in stage.take() if e.get("cue") == "hit")
    assert hit["damage"] == 4
    assert "crit" not in hit


def test_a_critical_hit_says_so_on_its_hit_cue_for_the_bigger_cartoon():
    stage = real_stage(Dice(*ROMAN_FIRST, 20, 8, 8))
    stage.attack("roman", "nib", "quarterstaff")
    hit = next(e for e in stage.take() if e.get("cue") == "hit")
    assert hit["crit"] is True


# join review (fight_over_probe.py): the fight's end brought a downed Roman round at 1 HP with only the quiet state
# beat fight_over, so he stood up by a plain sync. Whoever comes round has its own rise cue, before the quiet beat,
# and the quiet beat changes no figure.
def test_a_hero_down_in_a_won_fight_comes_round_at_1_with_a_rise_cue():
    stage = real_stage(Dice(*ROMAN_FIRST))
    stage.start_fight(["nib", "gorp"], opener="roman")
    stage.take()
    roman = stage.game.figures["roman"]
    roman.hp, roman.down = 0, True
    stage.finish_fight()
    events = stage.take()
    assert [(e["kind"], e.get("cue") or e.get("what"), e.get("who")) for e in events] == [
        ("cue", "rise", "roman"),
        ("state", "fight_over", None),
    ]
    assert events[0]["amount"] == 1
    risen = next(f for f in events[0]["state"]["figures"] if f["id"] == "roman")  # the cue's state: after it
    assert risen["hp"] == 1 and not risen.get("down")
    assert events[0]["state"]["figures"] == events[1]["state"]["figures"]


def test_a_fight_that_ends_with_nobody_down_has_only_the_quiet_beat():
    stage = real_stage(Dice(*ROMAN_FIRST))
    stage.start_fight(["nib", "gorp"], opener="roman")
    stage.take()
    stage.finish_fight()
    assert kinds_of(stage.take()) == ["fight_over"]
