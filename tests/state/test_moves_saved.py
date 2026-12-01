"""The moves' fight state and the ready replies are saved with the game; a save from before them loads them empty
(docs/action-panel.md section 2)."""

import json

from game.state import store
from game.state.model import Fight
from tests.table.real_world import real_game


def test_the_marks_and_the_replies_are_saved_and_loaded(tmp_path):
    game = real_game()
    game.fight = Fight(order=["roman", "nina", "nib", "gorp"], dodging=["roman"], helped={"nib": "nina"})
    game.fight.hidden, game.fight.reacted = ["nina"], ["gorp"]
    game.replies = ["Back away slowly"]
    store.save(game, tmp_path / "g.json")
    back = store.load(tmp_path / "g.json")
    assert back.fight.dodging == ["roman"] and back.fight.helped == {"nib": "nina"}
    assert back.fight.hidden == ["nina"] and back.fight.reacted == ["gorp"]
    assert back.replies == ["Back away slowly"]


def test_an_old_save_loads_with_no_marks_and_no_replies(tmp_path):
    game = real_game()
    game.fight = Fight(order=["roman", "nina", "nib", "gorp"])
    store.save(game, tmp_path / "g.json")
    data = json.loads((tmp_path / "g.json").read_text())
    for key in ("dodging", "disengaged", "hidden", "helped", "reacted", "reacting"):
        del data["fight"][key]
    del data["replies"]
    (tmp_path / "old.json").write_text(json.dumps(data))
    back = store.load(tmp_path / "old.json")
    assert back.fight.dodging == [] and back.fight.helped == {} and back.fight.reacting == ""
    assert back.replies == []
