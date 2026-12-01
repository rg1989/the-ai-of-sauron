"""The BOARD says "(sneaking)" after a sneaking hero's name, so the narration fits (docs/sight-and-sneak.md 2)."""

from game.dm.board_text import board_text
from tests.dm.fixtures import CONTENT, make_game


def hero_line(text: str, name: str) -> str:
    return next(line for line in text.splitlines() if line.startswith(f"- {name} "))


def test_a_sneaking_hero_is_marked_on_the_board_and_one_walking_normally_is_not():
    game = make_game()
    game.figures["roman"].sneaking = True
    text = board_text(game, CONTENT)
    assert hero_line(text, "Roman").startswith("- Roman (sneaking) (id roman")
    assert "(sneaking)" not in hero_line(text, "Nina")
