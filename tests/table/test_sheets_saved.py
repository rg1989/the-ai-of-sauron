"""The sheets are game state (docs/heroes.md section 1): a copy of each hero's content sheet at Begin, saved with
the game; an old save without them takes them from the content at load, with the armour worn as its AC counted."""

import json
from dataclasses import asdict

from game.rules.sheets import fill
from game.state import store
from game.state.model import Seat
from game.table.setup import begin, new_game
from tests.table.real_world import real_content, real_game
from tests.table.tables import close, make_table


def test_begin_copies_each_heroes_sheet_into_the_game():
    content = real_content()
    game = new_game(content, "g-1")
    game.seats = [Seat(1, "roman", "host", "Roman"), Seat(2, "nina", "guest-1", "Nina")]
    begin(game, content)
    assert sorted(game.sheets) == ["nina", "roman"]
    assert game.sheets["roman"] == content.heroes["roman"] and game.sheets["roman"] is not content.heroes["roman"]
    nina = game.figures["nina"]
    assert nina.wears["body"].item == "leather-armor" and nina.ac == 13


def test_the_sheets_are_saved_and_loaded(tmp_path):
    game = real_game()
    game.sheets = {"roman": {"id": "roman", "level": 2}}
    store.save(game, tmp_path / "g.json")
    assert store.load(tmp_path / "g.json").sheets == {"roman": {"id": "roman", "level": 2}}


def test_an_old_save_takes_the_sheets_from_the_content_and_wears_its_armour():
    content = real_content()
    game = real_game()
    nina = game.figures["nina"]
    del nina.wears["body"]
    nina.ac = 13
    fill(game, content)
    assert sorted(game.sheets) == ["nina", "roman"]
    assert nina.wears["body"].item == "leather-armor" and nina.ac == 13


def test_the_table_fills_the_sheets_of_a_loaded_game(tmp_path):
    game = real_game()
    data = json.loads(json.dumps(asdict(game)))
    data.pop("sheets")
    path = tmp_path / "saves" / "current.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(data))
    table = make_table(tmp_path)
    try:
        assert sorted(table.game.sheets) == ["nina", "roman"]
    finally:
        close(table)
