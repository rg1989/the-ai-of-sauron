"""The BOARD tells who is gone (play-1: Folio said "Gorp flutters home to my pages" twice for a Gorp who fled down the
well, the narrator had Gorp's ears perk up in Thimblewick after he fled, and "shall Nib lead you on" right after Nib
burst into pages)."""

from game.dm.board_text import board_text
from tests.dm.fixtures import CONTENT, make_game


def test_a_caught_creature_is_told_as_pages_at_home():
    game = make_game()
    game.figures["nib"].status = "caught"
    text = board_text(game, CONTENT)
    assert "NOT HERE ANY MORE" in text
    line = next(row for row in text.splitlines() if row.startswith("- Nib"))
    assert "caught" in line and "pages" in line and "Folio" in line


def test_a_creature_that_fled_to_another_zone_is_told_as_gone_there():
    game = make_game()
    game.figures["gorp"].zone = "underburrow"
    text = board_text(game, CONTENT)
    line = next(row for row in text.splitlines() if row.startswith("- Gorp"))
    assert "The Underburrow" in line and "not caught" in line


def test_nobody_gone_tells_nothing():
    assert "NOT HERE ANY MORE" not in board_text(make_game(), CONTENT)


def test_someone_who_was_always_elsewhere_is_not_listed():
    text = board_text(make_game(), CONTENT)
    assert "Snikk" not in text


def test_a_creature_caught_in_another_zone_is_still_told_as_gone():
    # play-2 finding 3: in the Underburrow Folio asked the heroes to "sneak up on Gorp", caught in Thimblewick
    game = make_game()
    game.figures["gorp"].status = "caught"
    game.zone = "underburrow"
    line = next(row for row in board_text(game, CONTENT).splitlines() if row.startswith("- Gorp"))
    assert "caught" in line and "Gone for good" in line
