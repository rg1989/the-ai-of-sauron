"""Burning Hands and Thunderwave by the SRD 5.2.1 (docs/heroes.md section 8): a 15-ft cone and a 15-ft cube from the
caster toward a foe. Each creature in it that the caster can see saves; the damage is rolled once, half on a save;
Thunderwave pushes those who failed 2 squares away. Real content: Thimblewick's market square, open floor east of
the wall at column 22 (x 22 is a wall on rows 22 to 24, a house behind it)."""

import copy

from game.rules import levels
from game.rules.attack import resolve
from tests.rules.boards import Dice
from tests.rules.test_spell_fixes import _caster
from tests.table.real_world import real_content, real_game

AWAY = (40, 30)


def board(level: int = 1, **at) -> object:
    """Roman the wizard at (24, 23) with both spells; everyone the test does not place stands far away."""
    game = real_game({"roman": "Y24", "nina": "B2"})
    _caster(game, "roman", level, "burning-hands", "thunderwave")
    for n, fid in enumerate(("nina", "nib", "gorp", "folio", "maple", "grand-pie")):
        game.figures[fid].cell = at.get(fid.replace("-", "_"), (AWAY[0] + n, AWAY[1]))
    for fid in ("nib", "gorp", "nina", "grand-pie"):
        game.figures[fid].hp = game.figures[fid].max_hp = 30
    return game


def test_burning_hands_catches_two_foes_and_a_friend_in_the_cone_and_not_a_foe_beside_it():
    game = board(nib=(27, 23), gorp=(26, 22), nina=(26, 24), grand_pie=(25, 22))
    result = resolve(game, real_content(), "roman", "nib", "burning-hands", Dice(1, 2, 3, 2, 20, 2))
    assert [s["target"] for s in result["strikes"]] == ["gorp", "nina", "nib"]  # the nearest first
    assert [s["saved"] for s in result["strikes"]] == [False, True, False]
    assert [s["damage"] for s in result["strikes"]] == [6, 3, 6]  # 3d6 rolled once: 6, half on the save
    assert game.figures["grand-pie"].hp == 30 and result["slot"] == 1
    assert [27, 23] in result["area"] and [25, 22] not in result["area"] and len(result["area"]) == 7


def test_a_foe_behind_a_wall_is_not_caught_and_the_wall_is_not_in_the_area():
    game = board(nib=(23, 23), gorp=(21, 23))
    result = resolve(game, real_content(), "roman", "nib", "burning-hands", Dice(1, 1, 1, 2))
    assert [s["target"] for s in result["strikes"]] == ["nib"]
    assert result["area"] == [[23, 23]] and game.figures["gorp"].hp == 30


def test_a_foe_four_squares_away_or_out_of_sight_is_refused_with_a_sentence():
    game = board(nib=(28, 23))
    assert resolve(game, real_content(), "roman", "nib", "burning-hands", Dice()) == (
        "Nib is out of range of the burning hands (4 squares)."
    )
    game.figures["nib"].cell = (21, 23)
    assert resolve(game, real_content(), "roman", "nib", "thunderwave", Dice()) == "Roman cannot see Nib from there."


def test_a_neutral_figure_in_the_shape_refuses_the_cast():
    game = board(nib=(27, 23), maple=(26, 22))
    found = resolve(game, real_content(), "roman", "nib", "burning-hands", Dice())
    assert found == "The burning hands would catch Maple Crumbsworth, who is no foe."


def test_a_higher_slot_adds_a_die_for_each_level_above_the_first():
    game = board(level=3, nib=(25, 23))
    result = resolve(game, real_content(), "roman", "nib", "burning-hands", Dice(1, 1, 1, 1, 2), slot=2)
    assert result["slot"] == 2 and result["damage"] == 4
    assert result["strikes"][0]["dice"]["rolls"] == [1, 1, 1, 1]


def test_thunderwave_pushes_those_who_failed_two_squares_the_farthest_first_and_not_who_saved():
    game = board(nib=(25, 23), gorp=(27, 23), nina=(26, 24))
    result = resolve(game, real_content(), "roman", "nib", "thunderwave", Dice(3, 3, 2, 20, 2))
    assert [s["target"] for s in result["strikes"]] == ["nib", "nina", "gorp"]
    assert [s["damage"] for s in result["strikes"]] == [6, 3, 6]
    pushes = [e for e in result["events"] if e[0] == "push"]
    assert pushes == [("push", [(27, 23), (28, 23), (29, 23)], "gorp"), ("push", [(25, 23), (26, 23), (27, 23)], "nib")]
    assert game.figures["gorp"].cell == (29, 23) and game.figures["nib"].cell == (27, 23)
    assert game.figures["nina"].cell == (26, 24)


def test_a_push_stops_at_a_wall():
    game = board(nib=(24, 23))
    game.figures["roman"].cell = (25, 23)
    result = resolve(game, real_content(), "roman", "nib", "thunderwave", Dice(1, 1, 2))
    assert [e for e in result["events"] if e[0] == "push"] == [("push", [(24, 23), (23, 23)], "nib")]
    assert game.figures["nib"].cell == (23, 23)


def test_a_wizards_level_up_offers_both_as_castable():
    roman = copy.deepcopy(real_content().heroes["roman"])
    found = levels.level_up(roman, real_content())
    book = next(p for p in found["pending"]["picks"] if p["id"] == "book")
    texts = {o["id"]: o["text"] for o in book["options"]}
    assert "not in play" not in texts["burning-hands"] and "not in play" not in texts["thunderwave"]
