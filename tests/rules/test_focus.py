"""A spell brings the casting weapon back (docs/action-panel.md section 5.5): the hero's own focus (`"focus"` in its
file, the wizards' quarterstaff) in the pack of a hero who holds none is readied as the hero casts, before the cast's
own events. A hero with no focus, or one already holding it, changes nothing; a refused cast changes nothing."""

import copy
import random

from game.rules.attack import resolve
from game.rules.sheets import refresh
from game.state.model import Fight, Held
from tests.table.real_world import real_content, real_game, real_stage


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


def test_the_focus_is_the_heros_own_not_the_items():
    content = real_content()
    assert "focus" not in content.items["quarterstaff"]
    wizards = {"roman", "ozzie-puddlegum", "pyrrick-kettlescale"}
    assert {hero for hero, sheet in content.heroes.items() if sheet.get("focus")} == wizards
    assert all(content.heroes[hero]["focus"] == "quarterstaff" for hero in wizards)


def test_a_hero_with_no_focus_keeps_the_hands_when_casting_with_a_staff_in_the_pack():
    game = real_game({"sister-marigold-sunbeam": "L23", "nina": "J23"})
    content = real_content()
    cleric = game.figures["sister-marigold-sunbeam"]
    cleric.pack.append(Held("quarterstaff"))
    refresh(game, content, cleric)
    hands = dict(cleric.holds)
    game.fight = Fight(order=[cleric.id, "nib"], move_left=6)
    told = []
    found = resolve(game, content, cleric.id, "nib", "sacred-flame", random.Random(1), told.append)
    assert isinstance(found, dict), found
    assert "draw" not in [event[0] for event in told]
    assert cleric.holds == hands and "quarterstaff" in [h.item for h in cleric.pack]


def test_a_cast_readies_the_staff_from_the_pack_before_its_own_events():
    game, content = fighting()
    roman = holding(game, content, {"right": "dagger"}, ["quarterstaff", "dagger"])
    told = []
    found = resolve(game, content, "roman", "nib", "fire-bolt", random.Random(3), told.append)
    assert isinstance(found, dict)
    assert told[0] == ("draw", "roman")
    assert roman.holds == {"right": Held("quarterstaff")}
    assert sorted(h.item for h in roman.pack) == ["dagger", "dagger"]


def test_a_cast_with_the_staff_in_hand_or_no_focus_changes_nothing():
    game, content = fighting()
    told = []
    resolve(game, content, "roman", "nib", "fire-bolt", random.Random(3), told.append)
    assert "draw" not in [event[0] for event in told]
    assert game.figures["roman"].holds == {"right": Held("quarterstaff")}

    game, content = fighting()
    roman = holding(game, content, {"right": "dagger"}, ["dagger"])
    told = []
    resolve(game, content, "roman", "nib", "fire-bolt", random.Random(3), told.append)
    assert "draw" not in [event[0] for event in told]
    assert roman.holds == {"right": Held("dagger")}


def test_magic_weapon_on_oneself_lands_on_the_weapon_held_and_keeps_the_hands():
    """A spell whose effect is on a held weapon readies no focus: the dagger in the hand gets the +1."""
    game, content = fighting()
    sheet = copy.deepcopy(content.heroes["roman"])
    sheet["level"] = 3
    sheet["spells"]["prepared"] = [*sheet["spells"]["prepared"], "magic-weapon"]
    sheet["spells"]["book"] = [*sheet["spells"].get("book", []), "magic-weapon"]
    game.sheets["roman"] = sheet
    roman = holding(game, content, {"right": "dagger"}, ["quarterstaff", "dagger"])
    told = []
    found = resolve(game, content, "roman", "roman", "magic-weapon", random.Random(1), told.append)
    assert isinstance(found, dict), found
    assert "draw" not in [event[0] for event in told]
    assert roman.holds == {"right": Held("dagger")}
    assert [e["item"] for e in roman.effects if e["kind"] == "weapon"] == ["dagger"]


def test_a_refused_cast_changes_nothing():
    game, content = fighting()
    roman = holding(game, content, {"right": "dagger"}, ["quarterstaff"])
    game.fight.action_used = True
    refused = resolve(game, content, "roman", "nib", "fire-bolt", random.Random(3))
    assert isinstance(refused, str)
    assert roman.holds == {"right": Held("dagger")}


def test_the_stage_shows_the_staff_readied_before_the_cast():
    stage = real_stage(random.Random(3), {"roman": "L23", "nina": "J23"})
    stage.game.fight = Fight(order=["roman", "nib"], move_left=7)
    holding(stage.game, stage.content, {"right": "dagger"}, ["quarterstaff"])
    stage.attack("roman", "nib", "fire-bolt")
    events = stage.take()
    cues = [e.get("cue") or e["kind"] for e in events]
    assert cues[0] == "equip" and events[0]["who"] == "roman"
    assert events[0]["text"] == "Roman draws the quarterstaff."
    roman = next(f for f in events[0]["state"]["figures"] if f["id"] == "roman")
    assert roman["holds"]["right"]["item"] == "quarterstaff"
