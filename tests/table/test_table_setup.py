"""Setup (docs/integration.md section 6): a lobby game from the content, then one hero per seat at Begin."""

from game.state.model import Seat
from game.table.setup import begin, lobby_heroes, new_game
from tests.table.real_world import real_content


def test_a_new_game_is_a_lobby_on_the_start_zone_with_every_placed_person():
    content = real_content()
    game = new_game(content, "g-1")
    assert game.phase == "lobby" and game.id == "g-1"
    assert game.world == "dappled-downs" and game.act == "runaway-bestiary"
    assert game.zone == "thimblewick"
    assert game.zones_open == ["thimblewick", "underburrow"]
    assert set(game.figures) == set(content.act.people)
    assert game.figures["snikk"].zone == "underburrow"
    assert game.seats == [] and game.fight is None


def test_a_new_game_opens_the_quests_that_are_not_hidden():
    content = real_content()
    game = new_game(content, "g-1")
    shown = [q["id"] for q in content.act.quests if not q.get("hidden")]
    assert sorted(game.quests) == sorted(shown)
    assert set(game.quests.values()) == {"open"}


def test_begin_puts_one_hero_per_seat_on_the_hero_spawns_and_the_companion_follows():
    content = real_content()
    game = new_game(content, "g-1")
    game.seats = [Seat(1, "roman", "host", "Roman"), Seat(2, "nina", "guest-1", "Nina")]
    begin(game, content)
    roman, nina = game.figures["roman"], game.figures["nina"]
    spawns = list(content.zones["thimblewick"].spawns)
    assert roman.cell == tuple(spawns[0]) and nina.cell == tuple(spawns[1])
    assert roman.seat == 1 and nina.seat == 2 and roman.side == "hero"
    assert game.phase == "play"
    assert game.figures["folio"].follows == "party"


def test_the_lobby_lists_every_ready_hero_and_who_took_it():
    content = real_content()
    game = new_game(content, "g-1")
    game.seats = [Seat(1, "nina", "guest-1", "Nina")]
    ready = lobby_heroes(game, content, names={"guest-1": "Nina"})
    assert [h["id"] for h in ready] == list(content.act.ready_heroes)
    nina = next(h for h in ready if h["id"] == "nina")
    assert nina["taken_by"] == "Nina" and nina["name"] == "Nina"
    assert nina["species"] and nina["class"]
    assert next(h for h in ready if h["id"] == "roman")["taken_by"] is None


def _with_spawns(content, spawns):
    from dataclasses import replace

    zone = replace(content.zones["thimblewick"], spawns=tuple(spawns))
    return replace(content, zones={**content.zones, "thimblewick": zone})


def test_more_seats_than_hero_spawns_still_puts_every_hero_on_a_square_of_their_own():
    real = real_content()
    content = _with_spawns(real, real.zones["thimblewick"].spawns[:2])
    game = new_game(content, "g-1")
    game.seats = [Seat(1, "roman", "host", "R"), Seat(2, "nina", "p2", "N"), Seat(3, "dottie-ironmuffin", "p3", "D")]
    begin(game, content)
    cells = [game.figures[h].cell for h in ("roman", "nina", "dottie-ironmuffin")]
    assert len(set(cells)) == 3


def test_a_start_zone_with_no_hero_spawn_is_an_error_not_the_corner():
    import pytest

    content = _with_spawns(real_content(), ())
    game = new_game(content, "g-1")
    game.seats = [Seat(1, "roman", "host", "R")]
    with pytest.raises(ValueError, match="hero spawn"):
        begin(game, content)
