"""The basic moves of a turn by the SRD 5.2.1 (game/rules/moves.py): Dash, Disengage, Dodge, Help and Shove, and a
rogue's Cunning Action as bonus actions. Real content, Well Lane (Roman L23, Nina J23, Nib K23, Gorp M24)."""

from game.rules import fight, moves
from game.state.model import Fight
from tests.rules.boards import Dice
from tests.table.real_world import real_content, real_game


def fighting(first: str = "roman", heroes: dict | None = None):
    game = real_game(heroes)
    order = [first] + [h for h in (heroes or {"roman": "", "nina": ""}) if h != first] + ["nib", "gorp"]
    game.fight = Fight(order=order)
    fight.begin_turn(game)
    game.difficulty = "standard"
    return game, real_content()


def use(game, content, move: str, target: str | None = None, rng=None, who: str = "roman"):
    return moves.use(game, content, who, move, target or who, rng)


def test_dash_adds_the_speed_to_the_movement_left_and_spends_the_action():
    game, content = fighting()
    speed = game.figures["roman"].speed
    result = use(game, content, "dash")
    assert game.fight.move_left == 2 * speed and game.fight.action_used and not game.fight.bonus_used
    assert result["fact"] == f"Roman dashes: {speed} more squares this turn."
    assert result["events"] == [("feature", "roman")]


def test_a_move_refused_changes_nothing_and_says_why():
    game, content = fighting()
    game.fight.action_used = True
    assert use(game, content, "dodge") == "Roman has already used the action this turn."
    assert game.fight.dodging == []
    assert use(game, content, "dodge", who="nina") == "It is not Nina's turn."


def test_a_move_is_only_in_a_fight():
    game, content = real_game(), real_content()
    assert use(game, content, "dodge") == "Only in a fight."


def test_disengage_and_dodge_set_their_marks():
    game, content = fighting()
    use(game, content, "disengage")
    assert game.fight.disengaged == ["roman"]
    game.fight.action_used = False
    use(game, content, "dodge")
    assert game.fight.dodging == ["roman"]


def test_dodge_lasts_until_the_dodgers_next_turn_and_disengage_for_the_turn():
    game, content = fighting()
    use(game, content, "dodge")
    fight.end_turn(game)
    assert game.fight.current == "nina" and game.fight.dodging == ["roman"]
    game.fight.disengaged.append("nina")
    fight.end_turn(game)
    assert game.fight.disengaged == [] and game.fight.dodging == ["roman"]
    while game.fight.current != "roman":
        fight.end_turn(game)
    assert game.fight.dodging == []


def test_help_needs_a_foe_beside_the_helper():
    game, content = fighting()
    assert use(game, content, "help", "nib") is not None and game.fight.helped == {"nib": "roman"}
    game, content = fighting("nina", {"nina": "J23", "roman": "B2"})
    assert use(game, content, "help", "gorp", who="nina") == "Gorp is not beside Nina."
    assert use(game, content, "help", "nina", who="nina") == "Nina needs a foe beside them for Help."


def test_help_ends_at_the_start_of_the_helpers_next_turn():
    game, content = fighting()
    use(game, content, "help", "nib")
    fight.end_turn(game)
    assert game.fight.helped == {"nib": "roman"}
    while game.fight.current != "roman":
        fight.end_turn(game)
    assert game.fight.helped == {}


def test_shove_pushes_a_foe_that_fails_its_save_one_square_away():
    game, content = fighting(heroes={"roman": "L23", "nina": "B2"})
    nib = game.figures["nib"]  # K23, west of Roman at L23
    start = nib.cell
    result = use(game, content, "shove", "nib", Dice(2))  # dex save +2: 4 against DC 8 - 1 + 2 = 9
    assert result["save"]["ability"] == "dex" and result["save"]["dc"] == 9 and not result["save"]["success"]
    assert nib.cell == (start[0] - 1, start[1]) and game.fight.action_used
    assert [e[0] for e in result["events"]] == ["save", "push"]


def test_shove_does_nothing_when_the_foe_saves_or_the_square_is_taken():
    game, content = fighting(heroes={"roman": "L23", "nina": "B2"})
    start = game.figures["nib"].cell
    result = use(game, content, "shove", "nib", Dice(15))
    assert result["save"]["success"] and game.figures["nib"].cell == start
    assert [e[0] for e in result["events"]] == ["save"]
    game, content = fighting()  # Nina stands on J23, the square behind Nib
    result = use(game, content, "shove", "nib", Dice(1))
    assert not result["save"]["success"] and game.figures["nib"].cell == start
    assert "nowhere to go" in result["fact"]


def test_cunning_action_is_a_bonus_action_only_for_a_rogue_who_has_it():
    game, content = fighting()
    assert use(game, content, "cunning-dash") == "Roman has no Cunning Action."
    game, content = fighting("nettle-quickpocket", {"nettle-quickpocket": "L23", "nina": "J23"})
    game.sheets.setdefault("nettle-quickpocket", dict(content.heroes["nettle-quickpocket"]))
    game.sheets["nettle-quickpocket"]["features"] = [
        *content.heroes["nettle-quickpocket"]["features"],
        "cunning-action",
    ]
    use(game, content, "cunning-disengage", who="nettle-quickpocket")
    assert game.fight.bonus_used and not game.fight.action_used
    assert game.fight.disengaged == ["nettle-quickpocket"]


def test_offered_lists_the_six_and_the_cunning_three_for_a_rogue():
    assert [m.id for m in moves.offered({})] == ["dash", "disengage", "dodge", "hide", "help", "shove"]
    rogue = [m.id for m in moves.offered({"features": ["cunning-action"]})]
    assert rogue[-3:] == ["cunning-dash", "cunning-disengage", "cunning-hide"]
