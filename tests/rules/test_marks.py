"""What the moves leave on the board (game/rules/marks.py, hide.py): Dodge, Hidden and Help at roll time, Hide's
Stealth check, a foe finding a hidden hero, and the creatures' choice of target. Real content, Well Lane."""

from game.rules import fight, hide, marks, moves, saves, tactics
from game.rules.attack import resolve
from game.state.model import Fight
from tests.rules.boards import Dice
from tests.table.real_world import real_content, real_game


def fighting(order, heroes=None):
    game = real_game(heroes)
    game.fight = Fight(order=list(order))
    fight.begin_turn(game)
    game.difficulty = "standard"
    return game, real_content()


def test_an_attack_on_a_dodging_hero_has_disadvantage():
    game, content = fighting(["nib", "roman", "nina", "gorp"])
    game.fight.dodging = ["roman"]
    claws = resolve(game, content, "nib", "roman", "claws", Dice(18, 3))  # pack tactics too: the two cancel
    assert claws["dis"] and "Dodging: disadvantage" in claws["notes"]
    assert "Pack tactics: advantage" in claws["notes"]  # the card says why one die was rolled, not two


def test_a_dodging_hero_has_advantage_on_dexterity_saves():
    game, content = fighting(["nib", "roman", "nina", "gorp"])
    game.fight.dodging = ["roman"]
    out = saves.save(game, content, game.figures["roman"], "dex", 10, Dice(3, 17))
    assert out["adv"] and "Dodging: advantage" in out["notes"]
    out = saves.save(game, content, game.figures["roman"], "con", 10, Dice(3))
    assert not out["adv"]


def test_the_next_attack_of_a_helpers_ally_has_advantage_and_uses_the_help():
    game, content = fighting(["nina", "roman", "nib", "gorp"], {"roman": "L23", "nina": "J22"})
    game.fight.helped = {"nib": "roman"}
    blow = resolve(game, content, "nina", "nib", "dagger", Dice(4, 16, 2))
    assert blow["adv"] and "Help: advantage against Nib" in blow["notes"]
    assert game.fight.helped == {}


def test_the_helper_itself_gets_no_advantage_from_its_own_help():
    game, content = fighting(["roman", "nina", "nib", "gorp"])
    game.fight.helped = {"nib": "roman"}
    blow = resolve(game, content, "roman", "nib", "quarterstaff", Dice(4, 2))
    assert not blow["adv"] and game.fight.helped == {"nib": "roman"}


def test_hide_is_refused_while_a_foe_sees_the_hero():
    game, content = fighting(["roman", "nina", "nib", "gorp"])
    assert moves.use(game, content, "roman", "hide", "roman", Dice(20)) == "A foe can see Roman: nowhere to hide."
    assert not game.fight.action_used


def test_hide_out_of_sight_rolls_stealth_against_15():
    game, content = fighting(["roman", "nina", "nib", "gorp"], {"roman": "B2", "nina": "J23"})
    result = moves.use(game, content, "roman", "hide", "roman", Dice(18))
    assert result["check"]["dc"] == 15 and result["check"]["success"]
    assert game.fight.hidden == ["roman"] and game.fight.action_used
    assert marks.of(game, "roman") == ["hidden"]
    game, content = fighting(["roman", "nina", "nib", "gorp"], {"roman": "B2", "nina": "J23"})
    result = moves.use(game, content, "roman", "hide", "roman", Dice(2))
    assert not result["check"]["success"] and game.fight.hidden == [] and game.fight.action_used


def test_a_hidden_hero_attacks_with_advantage_and_is_found_by_it():
    game, content = fighting(["nina", "roman", "nib", "gorp"], {"roman": "B2", "nina": "J22"})
    game.fight.hidden = ["nina"]
    blow = resolve(game, content, "nina", "nib", "dagger", Dice(4, 16, 2))
    assert blow["adv"] and "Hidden: advantage" in blow["notes"]
    assert game.fight.hidden == []


def test_attacks_against_a_hidden_hero_have_disadvantage():
    game, content = fighting(["nib", "roman", "nina", "gorp"])
    game.fight.hidden = ["roman"]
    claws = resolve(game, content, "nib", "roman", "claws", Dice(18, 3))
    assert claws["dis"] and "Hidden: disadvantage" in claws["notes"]


def test_a_foe_that_sees_a_hidden_hero_at_the_start_of_its_turn_finds_it():
    game, content = fighting(["nib", "roman", "nina", "gorp"], {"roman": "L23", "nina": "B2"})
    game.fight.hidden = ["roman", "nina"]
    assert hide.find(game, content, "nib") == ["roman"]
    assert game.fight.hidden == ["nina"]


def test_casting_a_spell_ends_hidden():
    game, content = fighting(["roman", "nina", "nib", "gorp"], {"roman": "J20", "nina": "B2"})
    game.fight.hidden = ["roman"]
    result = resolve(game, content, "roman", "nib", "fire-bolt", Dice(15, 5, 4))
    assert isinstance(result, dict) and game.fight.hidden == []


def test_creatures_choose_a_hero_who_is_not_hidden():
    game, content = fighting(["nib", "roman", "nina", "gorp"], {"roman": "L23", "nina": "J23"})
    plan = tactics.plan(game, content, "nib")
    hit = plan[0][1]
    game.fight.hidden = [hit]
    other = "nina" if hit == "roman" else "roman"
    assert tactics.plan(game, content, "nib")[0][1] == other


def test_marks_outside_a_fight_are_none():
    game = real_game()
    assert marks.of(game, "roman") == []


def test_hide_behind_a_foes_back_out_of_earshot_is_allowed():
    """The cone (docs/sight-and-sneak.md): Nib looks away, Roman is 3 squares behind him; Gorp cannot see him."""
    game, content = fighting(["roman", "nina", "nib", "gorp"], {"roman": "K20", "nina": "B2"})
    game.figures["nib"].facing = 180
    game.figures["gorp"].facing = 90
    assert hide.refusal(game, content, game.figures["roman"]) is None
    game.figures["nib"].facing = 0
    assert hide.refusal(game, content, game.figures["roman"]) == "A foe can see Roman: nowhere to hide."


def test_a_foe_looking_away_does_not_find_a_hidden_hero_out_of_earshot():
    game, content = fighting(["nib", "roman", "nina", "gorp"], {"roman": "K20", "nina": "B2"})
    game.fight.hidden = ["roman"]
    game.figures["nib"].facing = 180
    assert hide.find(game, content, "nib") == []
    game.figures["nib"].facing = 0
    assert hide.find(game, content, "nib") == ["roman"]
