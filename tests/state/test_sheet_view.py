"""Every hero figure in the snapshot carries its sheet (docs/heroes.md section 2): public, the same for every
screen. The numbers, the abilities and skills, the attacks of what it holds, the features (marked when the board
does not run them yet), the gear slots and the pack with each item's card. The turn bar's attacks say their cost,
group, level and aim."""

from game.state.view import snapshot
from tests.table.real_world import real_content, real_game

FLOOR = {"open": True, "why": "", "busy": None}


def shown(hero: str, heroes=None) -> dict:
    game = real_game(heroes or {"roman": "L23", "nina": "J23"})
    state = snapshot(game, real_content(), FLOOR, ())
    return next(f for f in state["figures"] if f["id"] == hero)


def test_romans_sheet_has_the_books_numbers():
    sheet = shown("roman")["sheet"]
    assert sheet["level"] == 1 and sheet["class"] == {"id": "wizard", "name": "Wizard"}
    assert sheet["subclass"] is None and sheet["species"] == "Half-elf" and sheet["background"] == "Sage"
    assert (sheet["prof"], sheet["passive"], sheet["init"], sheet["speed"], sheet["ac"]) == (2, 13, 1, 7, 11)
    assert sheet["ac_from"] == "no armour" and (sheet["hp"], sheet["max_hp"]) == (8, 8)
    assert sheet["hit_dice"] == {"die": 6, "left": 1, "max": 1}
    assert len(sheet["abilities"]) == 6 and len(sheet["skills"]) == 18
    assert sheet["pending"] is None and sheet["warnings"] == []
    magic = sheet["spellcasting"]
    assert (magic["ability"], magic["dc"], magic["attack"], magic["can_prepare"]) == ("int", 13, 5, 4)
    assert magic["slots"] == [{"level": 1, "max": 2, "left": 2}]


def test_the_sheet_lists_the_attacks_with_their_words():
    staff = next(a for a in shown("roman")["sheet"]["attacks"] if a["id"] == "quarterstaff")
    assert staff == {
        "id": "quarterstaff",
        "name": "Quarterstaff",
        "to_hit": 1,
        "damage": "1d8-1",
        "type": "bludgeoning",
        "reach": "melee",
        "notes": "two hands",
    }
    names = [a["name"] for a in shown("roman")["sheet"]["attacks"]]
    assert "Fire bolt" in names and names[-1] == "Unarmed strike"


def test_features_say_where_they_come_from_and_whether_they_are_in_play():
    features = {f["id"]: f for f in shown("nettle-quickpocket", {"nettle-quickpocket": "L23"})["sheet"]["features"]}
    assert features["expertise"]["source"] == "Rogue 1" and features["expertise"]["play"] is True
    assert features["sneak-attack"]["play"] is True
    assert features["thieves-cant"]["play"] is False
    assert features["alert"]["source"] == "Origin feat" and features["alert"]["play"] is True
    luck = features["luck"]
    assert luck["source"] == "Halfling" and luck["uses"] is None


def test_a_feature_with_uses_counts_them():
    features = {f["id"]: f for f in shown("dottie-ironmuffin", {"dottie-ironmuffin": "L23"})["sheet"]["features"]}
    assert features["second-wind"]["uses"] == {"left": 2, "max": 2, "back": "short", "short": 1}
    assert features["stonecunning"]["uses"] == {"left": 2, "max": 2, "back": "long"}


def test_the_gear_shows_the_slots_and_the_pack_with_item_cards():
    gear = shown("nina")["sheet"]["gear"]
    assert [s["slot"] for s in gear["slots"]] == ["right", "left", "body"]
    right, left, body = gear["slots"]
    assert right["name"] == "Right hand" and left["item"] is None and body["name"] == "Armour"
    assert right["item"] == {
        "item": "dagger",
        "skin": "dagger-bard",
        "name": "Dagger",
        "kind": "weapon",
        "icon": "it-dagger",
        "lines": ["1d4 piercing", "Simple melee weapon", "Finesse · Light · Thrown (4/12) · Nick"],
        "weight": 1,
        "slots": ["right", "left"],
    }
    assert body["item"]["lines"] == ["AC 11 + Dex", "Light armour"] and body["item"]["icon"] == "it-leather"
    assert [(e["item"], e["count"], e["name"]) for e in gear["pack"]] == [("dagger", 1, "Dagger")]  # the 2nd dagger


def test_the_turn_bar_attacks_say_cost_group_level_and_aim():
    attacks = {a["id"]: a for a in shown("nina")["attacks"]}
    dagger, heal = attacks["dagger"], attacks["healing-word"]
    assert (dagger["cost"], dagger["group"], dagger["level"], dagger["aim"]) == ("action", "weapon", 0, "foe")
    assert (heal["group"], heal["level"], heal["aim"]) == ("spell", 1, "friend")
    assert attacks["vicious-mockery"]["group"] == "cantrip"
