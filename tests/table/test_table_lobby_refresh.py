"""A saved lobby never keeps old numbers. 2026-11-15: the owner's lobby of that morning still held Nib and Gorp at AC
12, claws +2 after the act made them easier, so his next game would have been the hard one (LESSONS R39). Since the
menu (docs/SPEC.md section 5b) a saved lobby loads as the menu, and the next game is made from today's content. A
game in play is a snapshot: it keeps the numbers it began with. "Older content" here is any other pair of numbers."""

from game.state import store
from game.table.cast import figure_of_person
from tests.table.real_world import real_content
from tests.table.tables import HOST, STORY, close, make_table


def harden(path) -> None:
    """The save on disk as an older content made it: Nib at AC 15, claws +6."""
    game = store.load(path)
    game.figures["nib"].ac = 15
    game.figures["nib"].attacks[0].to_hit = 6
    store.save(game, path)


def numbers(table) -> tuple[int, int]:
    nib = table.game.figures["nib"]
    return nib.ac, nib.attacks[0].to_hit


def todays() -> tuple[int, int]:
    nib = figure_of_person(real_content().act.people["nib"])  # the kind's numbers with the act's own on top
    return nib.ac, nib.attacks[0].to_hit


def test_a_saved_lobby_with_older_numbers_is_the_menu_and_the_next_game_has_todays(tmp_path):
    first = make_table(tmp_path)
    first.subscribe(HOST)
    first.command(HOST, "claim", {"hero": "roman"})
    close(first)
    harden(first.save_path)
    again = make_table(tmp_path, mode=None)
    try:
        assert again.game.phase == "menu" and again.game.figures == {}
        again.command(HOST, "new", {"campaign": STORY, "mode": "solo"})
        assert numbers(again) == todays() == (12, 2)
    finally:
        close(again)


def test_a_saved_game_in_play_keeps_the_numbers_it_began_with(tmp_path):
    first = make_table(tmp_path)
    first.subscribe(HOST)
    first.command(HOST, "claim", {"hero": "roman"})
    first.command(HOST, "begin", {})
    assert first.idle(10)
    close(first)
    harden(first.save_path)
    again = make_table(tmp_path)
    try:
        assert numbers(again) == (15, 6)
    finally:
        close(again)
