"""The common moves are always in a hero's `attacks` (docs/action-panel.md section 5.5), each with `calm`: whether
it works outside a fight. Shove is calm; Dash, Disengage, Dodge and Help are not. Hide and the Cunning Action moves
are not sent outside a fight."""

from game.rules import fight
from game.state.model import Fight
from game.state.view import snapshot
from tests.table.real_world import real_content, real_game

FLOOR = {"open": True, "why": "", "busy": None}


def common(game, hero: str) -> dict:
    state = snapshot(game, real_content(), FLOOR, ())
    figure = next(f for f in state["figures"] if f["id"] == hero)
    return {e["id"]: e for e in figure["attacks"] if e["group"] == "common"}


def rogue(in_fight: bool):
    game = real_game({"nettle-quickpocket": "L23", "nina": "J23"})
    game.sheets["nettle-quickpocket"] = dict(real_content().heroes["nettle-quickpocket"])
    game.sheets["nettle-quickpocket"]["features"] = ["cunning-action"]
    if in_fight:
        game.fight = Fight(order=["nettle-quickpocket", "nina", "nib", "gorp"])
        fight.begin_turn(game)
    return game


def test_outside_a_fight_shove_is_calm_and_four_are_not():
    moves = common(real_game(), "roman")
    assert list(moves) == ["dash", "disengage", "dodge", "help", "shove"]
    assert {key: move["calm"] for key, move in moves.items()} == {
        "dash": False,
        "disengage": False,
        "dodge": False,
        "help": False,
        "shove": True,
    }
    assert moves["shove"]["title"] == "Shove" and moves["shove"]["save"]["dc"] == 9


def test_in_a_fight_every_move_is_there_with_its_calm():
    game = real_game()
    game.fight = Fight(order=["roman", "nina", "nib", "gorp"])
    fight.begin_turn(game)
    moves = common(game, "roman")
    assert list(moves) == ["dash", "disengage", "dodge", "hide", "help", "shove"]
    assert [key for key, move in moves.items() if move["calm"]] == ["shove"]


def test_hide_and_the_cunning_moves_are_not_sent_outside_a_fight():
    assert not {"hide", "cunning-dash", "cunning-disengage", "cunning-hide"} & set(
        common(rogue(False), "nettle-quickpocket")
    )
    inside = common(rogue(True), "nettle-quickpocket")
    assert inside["cunning-hide"]["calm"] is False and inside["hide"]["calm"] is False
