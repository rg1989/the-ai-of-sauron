"""Sight on the real Thimblewick (docs/SPEC.md section 8a): what the snapshot sends, what the DM is told, what a line
may be spoken by, where a hero may walk, and the group walks of figures that move together."""

import pytest

from game.dm.board_text import board_text
from game.dm.lint import lint
from game.dm.reply import Say
from game.rules import sight
from game.rules.grid import parse_cell
from game.state.model import GroundItem, Seat
from game.state.view import snapshot
from game.table.refusal import Refused
from game.table.setup import begin, new_game
from game.table.stagehand import Stagehand
from tests.table.real_world import real_content, real_game

FLOOR = {"open": True, "why": None, "busy": None}


def opening():
    """The game as Begin leaves it: Roman and Nina in the Inkwell Tower with the Professor and Folio."""
    content = real_content()
    game = new_game(content, "g-test")
    game.seats = [Seat(1, "roman", "host"), Seat(2, "nina", "p2")]
    begin(game, content)
    return game, content


def in_the_tower():
    """Roman, Nina and Folio in the Inkwell Tower, its door shut; the party knows only what it sees."""
    game = real_game({"roman": "K12", "nina": "J12"}, known=False)
    game.figures["folio"].cell = parse_cell("I12")
    return game


def ids(shown) -> set[str]:
    return {f["id"] for f in shown["figures"]}


def test_in_the_tower_the_heroes_see_the_room_not_the_village():
    game, content = opening()
    seen = sight.seen(game, content)
    assert parse_cell("K11") in seen and parse_cell("I15") in seen  # the room and its shut door
    assert parse_cell("K18") not in seen and parse_cell("K23") not in seen  # the lane outside, Well Lane
    shown = snapshot(game, content, FLOOR, [])
    assert ids(shown) == {"roman", "nina", "folio", "professor"}
    assert shown["map"]["fog"]["seen"] == shown["map"]["fog"]["known"]


def test_out_of_the_door_the_village_opens_up_and_the_tower_room_stays_known():
    game, content = opening()
    stage = Stagehand(game, content)
    stage.walk("roman", "I15")
    stage.walk("roman", "K18")
    stage.walk("nina", "I15")
    known = sight.known(stage.game, content)
    assert parse_cell("K11") in known and parse_cell("K18") in known
    assert parse_cell("K21") in sight.seen(stage.game, content)


def test_a_hero_walks_only_to_known_squares():
    game, content = opening()
    stage = Stagehand(game, content)
    with pytest.raises(Refused, match="You have not seen that place yet."):
        stage.walk("roman", "K18")
    assert stage.take() == []


def test_nib_and_gorp_are_unseen_until_in_sight():
    game = in_the_tower()
    shown = snapshot(game, real_content(), FLOOR, [])
    assert "nib" not in ids(shown) and "gorp" not in ids(shown)
    game.figures["roman"].cell = parse_cell("K19")
    shown = snapshot(game, real_content(), FLOOR, [])
    assert {"nib", "gorp"} <= ids(shown)
    nib = next(f for f in shown["figures"] if f["id"] == "nib")
    assert nib["sight"] == 4 and "hidden" not in nib
    assert "sight" not in next(f for f in shown["figures"] if f["id"] == "roman")


def test_a_figure_in_a_shut_building_is_simply_not_seen():
    game = real_game()  # Roman and Nina in Well Lane, the tower door shut
    content = real_content()
    assert "professor" not in sight.in_sight(game, content)
    assert "professor" not in ids(snapshot(game, content, FLOOR, []))
    assert "- professor" not in board_text(game, content)
    problems = lint(Say("professor", "Do come back!"), game, content)
    assert "Professor Barnaby Quillfeather is out of sight: walk them into sight first." in problems


def test_a_hero_in_the_tower_sees_him_again():
    game = real_game({"roman": "K12", "nina": "J23"})
    assert "professor" in sight.in_sight(game, real_content())
    assert lint(Say("professor", "Do come back!"), game, real_content()) == []


def test_things_on_the_ground_out_of_sight_are_not_sent_or_told():
    game = real_game()
    game.ground += [GroundItem("g1", "pie", "thimblewick", (11, 23)), GroundItem("g2", "pie", "thimblewick", (40, 3))]
    shown = snapshot(game, real_content(), FLOOR, [])
    assert [g["id"] for g in shown["ground"]] == ["g1"]
    text = board_text(game, real_content())
    assert "- g1 |" in text and "- g2 |" not in text


def test_the_board_names_only_known_places_and_says_who_is_out_of_sight():
    game = in_the_tower()
    text = board_text(game, real_content())
    assert "Well Lane (" not in text and "- nib" not in text
    assert "walk them into sight first" in text


def test_a_narrator_line_cannot_have_an_unseen_figure_act_here():
    game = in_the_tower()
    problems = lint(Say("narrator", "Nib waves a pie at the heroes."), game, real_content())
    assert problems


def test_figures_that_walk_for_one_reason_walk_together_in_one_beat():
    stage = Stagehand(real_game(), real_content())
    moves = stage.walk_together([("nib", "L22"), ("folio", "I21")])
    events = stage.take()
    assert len(events) == 1 and events[0]["cue"] == "walk"
    assert [m["who"] for m in events[0]["moves"]] == ["nib", "folio"] == [m["who"] for m in moves]
    assert stage.game.figures["nib"].cell == parse_cell("L22")


def test_a_group_walk_that_cannot_be_made_changes_nothing_unless_told_to_skip():
    stage = Stagehand(real_game(), real_content())
    with pytest.raises(Refused):
        stage.walk_together([("folio", "I21"), ("nobody", "A1")])
    assert stage.take() == [] and stage.game.figures["folio"].cell == parse_cell("K21")
    skipped = []
    stage.walk_together([("nobody", "A1"), ("folio", "I21")], skip=lambda *why: skipped.append(why[0]))
    assert skipped == ["nobody"] and stage.take()[0]["who"] == "folio"


def test_a_speaker_out_of_sight_walks_into_sight():
    game = real_game({"roman": "K18", "nina": "J18"}, known=False)
    game.figures["folio"].cell = parse_cell("L18")
    content = real_content()
    assert "maple" not in sight.in_sight(game, content)
    stage = Stagehand(game, content)
    stage.into_sight(["maple", "roman"], 120)
    assert "maple" in sight.in_sight(stage.game, content)
    assert [e["who"] for e in stage.take()] == ["maple"]


def test_a_walk_nobody_sees_shows_nothing_and_one_into_sight_shows():
    stage = Stagehand(in_the_tower(), real_content())
    stage.walk_together([("maple", "X26")])
    assert stage.take() == []  # Maple walks in her bakery, far from the tower: no beat
    stage.walk_together([("maple", "X25"), ("folio", "K11")])
    events = stage.take()
    assert [e["who"] for e in events] == ["folio"]
