"""The weapon entries of a hero's `attacks` keep their places (the critic on two screens: the attack tiles changed
places after every weapon change). Their order in the snapshot is the hero's starting kit (what it holds, then its
inventory, in its content file), a weapon not in that kit after those by item id, a thrown entry right after its
weapon's melee entry, an off-hand entry right after those, the Punch last. Real content: Roman (staff in the right
hand, two daggers in the pack)."""

from game.rules.sheets import refresh
from game.state.model import Held
from game.state.view import snapshot
from tests.table.real_world import real_content, real_game

FLOOR = {"open": True, "why": "", "busy": None}
ROMAN = ["quarterstaff", "dagger", "dagger-thrown", "unarmed-strike"]


def weapon_ids(game, hero: str = "roman") -> list[str]:
    state = snapshot(game, real_content(), FLOOR, ())
    figure = next(f for f in state["figures"] if f["id"] == hero)
    return [entry["id"] for entry in figure["attacks"] if entry["group"] == "weapon"]


def holding(game, holds: dict, pack: list):
    roman = game.figures["roman"]
    roman.holds = {hand: Held(item) for hand, item in holds.items()}
    roman.pack = [Held(item) for item in pack]
    refresh(game, real_content(), roman)


def test_roman_s_weapon_entries_keep_their_order_with_the_staff_or_the_dagger_in_hand():
    game = real_game()
    assert weapon_ids(game) == ROMAN
    holding(game, {"right": "dagger"}, ["quarterstaff", "dagger"])
    assert weapon_ids(game) == ROMAN
    holding(game, {"right": "quarterstaff"}, ["dagger", "dagger"])
    assert weapon_ids(game) == ROMAN


def test_an_off_hand_entry_follows_its_weapon_and_a_weapon_not_in_the_kit_comes_after_by_id():
    game = real_game()
    holding(game, {"right": "dagger", "left": "dagger"}, ["quarterstaff", "spear", "handaxe"])
    ids = weapon_ids(game)
    assert ids[:3] == ["quarterstaff", "dagger", "dagger-thrown"]
    assert ids.index("dagger-offhand") == 3
    assert ids.index("handaxe") < ids.index("spear")
    assert ids.index("dagger-offhand") < ids.index("handaxe")
    assert ids[-1] == "unarmed-strike"
