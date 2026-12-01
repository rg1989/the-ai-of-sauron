"""A hero's `sneaking`, a figure's `cone` and `blindsight` and the fight's opening mark are saved with the game; a
save from before them loads a hero walking normally, a cone of 180 and no mark (docs/sight-and-sneak.md)."""

import json

from game.state import store
from game.state.model import Fight
from tests.table.real_world import real_game


def test_sneaking_cones_and_the_opening_mark_are_saved_and_loaded(tmp_path):
    game = real_game()
    game.figures["roman"].sneaking = True
    game.figures["nib"].cone = 120
    game.fight = Fight(order=["roman", "nib"], unseen={"by": "roman", "target": "nib"})
    store.save(game, tmp_path / "g.json")
    back = store.load(tmp_path / "g.json")
    assert back.figures["roman"].sneaking is True and back.figures["nib"].cone == 120
    assert back.figures["nib"].facing == 0
    assert back.fight.unseen == {"by": "roman", "target": "nib"}


def test_an_old_save_loads_walking_normally_with_the_default_cone(tmp_path):
    game = real_game()
    game.fight = Fight(order=["roman", "nib"])
    store.save(game, tmp_path / "g.json")
    data = json.loads((tmp_path / "g.json").read_text())
    for fig in data["figures"].values():
        for key in ("sneaking", "cone", "blindsight"):
            del fig[key]
    del data["fight"]["unseen"]
    (tmp_path / "old.json").write_text(json.dumps(data))
    back = store.load(tmp_path / "old.json")
    assert back.figures["roman"].sneaking is False and back.figures["nib"].cone == 180
    assert back.figures["wobbler"].blindsight == 0 and back.fight.unseen == {}
