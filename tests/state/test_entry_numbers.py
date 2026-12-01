"""The numbers of each entry of a hero's `attacks` in the snapshot (docs/action-panel.md section 2): to_hit, damage,
type, save, math and about; the common moves in a fight; every figure's marks; the DM's ready replies. Real content:
Roman (a wizard) and Nina (a bard) in Well Lane."""

from game.rules import fight
from game.state.model import Fight
from game.state.view import snapshot
from tests.table.real_world import real_content, real_game

FLOOR = {"open": True, "why": "", "busy": None}


def shown(game, hero: str) -> dict:
    state = snapshot(game, real_content(), FLOOR, ())
    figure = next(f for f in state["figures"] if f["id"] == hero)
    return {entry["id"]: entry for entry in figure["attacks"]}


def in_a_fight():
    game = real_game()
    game.fight = Fight(order=["roman", "nina", "nib", "gorp"])
    fight.begin_turn(game)
    return game


def test_a_weapon_entry_has_its_numbers_and_their_parts():
    staff = shown(real_game(), "roman")["quarterstaff"]
    assert staff["to_hit"] == 1 and staff["damage"] == "1d8-1" and staff["type"] == "bludgeoning"
    assert staff["save"] is None
    assert staff["math"] == {
        "to_hit": [["Strength", -1], ["Proficiency", 2]],
        "damage": [["1d8", None], ["Strength", -1]],
    }
    assert "Versatile (1d8 in two hands)" in staff["about"]


def test_a_spell_attack_has_its_bonus_and_its_words():
    bolt = shown(real_game(), "roman")["fire-bolt"]
    assert bolt["to_hit"] == 5 and bolt["damage"] == "1d10" and bolt["type"] == "fire" and bolt["save"] is None
    assert bolt["math"] == {"to_hit": [["Intelligence", 3], ["Proficiency", 2]], "damage": [["1d10", None]]}
    assert bolt["about"].startswith("Ranged spell attack")


def test_a_spell_the_target_saves_against_has_no_to_hit_but_its_save():
    flame = shown(real_game(), "nina")["sacred-flame"]
    assert flame["to_hit"] is None and flame["save"] == {"ability": "dex", "dc": 13}
    assert flame["math"]["dc"] == [["Base", 8], ["Proficiency", 2], ["Charisma", 3]]
    assert flame["math"]["damage"] == [["1d8", None]]


def test_a_heal_shows_its_healing_and_magic_missile_its_darts():
    word = shown(real_game(), "nina")["healing-word"]
    assert word["damage"] == "2d4+3" and word["math"]["damage"] == [["2d4", None], ["Charisma", 3]]
    darts = shown(real_game(), "roman")["magic-missile"]
    assert darts["to_hit"] is None and darts["damage"] == "3d4+3" and darts["type"] == "force"
    assert darts["math"]["damage"] == [["3d4", None], ["+1 a dart", 3]]


def test_a_feature_entry_has_its_words():
    inspire = shown(real_game(), "nina")["bardic-inspiration"]
    assert inspire["to_hit"] is None and inspire["damage"] == "1d6" and inspire["type"] == ""
    assert inspire["math"] == {"damage": [["1d6", None]]} and inspire["about"]


def test_every_entry_has_words():
    for hero in ("roman", "nina"):
        assert all(entry["about"] for entry in shown(in_a_fight(), hero).values())


def test_the_common_moves_are_entries_in_a_fight_and_outside_one():
    calm = shown(real_game(), "roman")
    assert calm["dodge"]["calm"] is False and calm["shove"]["calm"] is True and "hide" not in calm
    entries = shown(in_a_fight(), "roman")
    common = [e for e in entries.values() if e["group"] == "common"]
    assert [e["id"] for e in common] == ["dash", "disengage", "dodge", "hide", "help", "shove"]
    dodge = entries["dodge"]
    assert dodge["cost"] == "action" and dodge["kind"] == "move" and dodge["aim"] == "self" and dodge["left"] is None
    assert dodge["to_hit"] is None and dodge["damage"] == "" and dodge["math"] == {} and dodge["about"]
    shove = entries["shove"]
    assert shove["aim"] == "foe" and shove["reach"] == 1
    assert shove["save"] == {"ability": "str", "or": "dex", "dc": 9}
    assert shove["math"] == {"dc": [["Base", 8], ["Strength", -1], ["Proficiency", 2]]}


def test_a_rogue_with_cunning_action_has_its_bonus_moves():
    game = real_game({"nettle-quickpocket": "L23", "nina": "J23"})
    game.sheets["nettle-quickpocket"] = dict(real_content().heroes["nettle-quickpocket"])
    game.sheets["nettle-quickpocket"]["features"] = ["cunning-action"]
    game.fight = Fight(order=["nettle-quickpocket", "nina", "nib", "gorp"])
    entries = shown(game, "nettle-quickpocket")
    assert entries["cunning-hide"]["cost"] == "bonus" and entries["cunning-hide"]["name"] == "Cunning Action: Hide"


def test_every_figure_has_its_marks():
    game = in_a_fight()
    game.fight.dodging = ["roman"]
    game.fight.helped = {"nib": "nina"}
    state = snapshot(game, real_content(), FLOOR, ())
    marks = {f["id"]: f["marks"] for f in state["figures"]}
    assert marks["roman"] == ["dodging"] and marks["nib"] == ["helped"] and marks["nina"] == []
    calm = snapshot(real_game(), real_content(), FLOOR, ())
    assert all(f["marks"] == [] for f in calm["figures"])


def test_the_replies_are_in_the_snapshot_and_a_turn_change_empties_them():
    game = in_a_fight()
    game.replies = ["Draw my sword", "Back away slowly"]
    assert snapshot(game, real_content(), FLOOR, ())["replies"] == ["Draw my sword", "Back away slowly"]
    fight.end_turn(game)
    assert snapshot(game, real_content(), FLOOR, ())["replies"] == []
