"""A follower's walk in the hero's walk cue (docs/contracts.md section 3): it names the hero it follows and walks
the hero's own path."""

from tests.table.real_world import real_stage

FAR = {"roman": "T22", "nina": "J18"}  # out of the pie thieves' sight; Folio stands at K21


def test_a_followers_move_names_its_hero_and_ends_on_the_heros_path():
    stage = real_stage(heroes=dict(FAR))
    stage.walk("roman", (20, 18))
    cue = next(e for e in stage.take() if e.get("cue") == "walk")
    hero, folio = cue["moves"]
    assert (hero["who"], folio["who"], folio["follows"]) == ("roman", "folio", "roman")
    assert "follows" not in hero
    assert folio["path"][-1] == hero["path"][-2]
