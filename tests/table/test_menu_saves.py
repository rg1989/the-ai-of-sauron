"""What a save continues (docs/SPEC.md sections 5a and 5b): only a game in play goes on after a restart, with its
difficulty and the numbers it began with. A saved lobby (or menu) loads as the menu and keeps only the difficulty;
its v never goes back, so an open screen takes the menu."""

from game.state import store
from tests.table.tables import HOST, close, make_table


def test_a_save_in_play_continues(tmp_path):
    first = make_table(tmp_path, mode="solo")
    first.subscribe(HOST)
    first.command(HOST, "claim", {"hero": "roman"})
    first.command(HOST, "difficulty", {"level": "easy"})
    first.command(HOST, "begin", {})
    assert first.idle(10)
    game_id, v = first.game.id, first.game.v
    close(first)
    again = make_table(tmp_path, mode=None)
    try:
        assert again.game.phase == "play" and again.game.id == game_id and again.game.v >= v
        assert again.game.mode == "solo" and again.game.difficulty == "easy"
        assert [s.hero for s in again.game.seats] == ["roman"]
    finally:
        close(again)


def test_a_saved_lobby_loads_as_the_menu_with_its_difficulty(tmp_path):
    first = make_table(tmp_path, mode="multiplayer")
    first.subscribe(HOST)
    first.command(HOST, "claim", {"hero": "roman"})
    first.command(HOST, "difficulty", {"level": "hard"})
    v = first.game.v
    close(first)
    again = make_table(tmp_path, mode=None)
    try:
        state = again.state(HOST)
        assert state["phase"] == "menu" and state["seats"] == [] and state["figures"] == []
        assert state["difficulty"]["level"] == "hard" and state["v"] >= v
    finally:
        close(again)


def test_a_saved_menu_loads_as_the_menu(tmp_path):
    first = make_table(tmp_path, mode=None)
    first.subscribe(HOST)
    first.command(HOST, "difficulty", {"level": "standard"})
    close(first)
    assert store.load(first.save_path).phase == "menu"
    again = make_table(tmp_path, mode=None)
    try:
        assert again.game.phase == "menu" and again.game.difficulty == "standard"
    finally:
        close(again)


def test_a_lobby_saved_before_the_difficulty_loads_as_the_menu_at_story(tmp_path):
    first = make_table(tmp_path, mode="multiplayer")
    close(first)
    game = store.load(first.save_path)
    game.difficulty = ""  # store.game_from reads an empty level as a save from before the setting
    store.save(game, first.save_path)
    again = make_table(tmp_path, mode=None)
    try:
        assert again.game.phase == "menu" and again.game.difficulty == "story"
    finally:
        close(again)
