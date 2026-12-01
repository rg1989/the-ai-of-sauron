"""The table's watch read (docs/sight-and-sneak.md section 4, game/table/watch_read.py): any player with a seat, or
the host, reads what a non-hero figure the party sees now watches; anything else is 404 "Not in sight."."""

import pytest

from game.table.errors import Refused
from tests.table.real_world import real_game
from tests.table.tables import HOST, close, make_table

P2 = type(HOST)("p2", "")
NOBODY = type(HOST)("c-watcher", "")


@pytest.fixture
def table(tmp_path):
    made = make_table(tmp_path)
    made.game = real_game({"roman": "K19", "nina": "J18"})  # up Well Lane, Nib in sight
    yield made
    close(made)


def test_a_seated_player_and_the_host_read_a_figures_watch(table):
    found = table.watch(P2, "nib")
    assert set(found) == {"id", "facing", "cone", "sight", "speed", "sees", "sneak", "walks"}
    assert (found["id"], found["facing"], found["cone"], found["sight"], found["speed"]) == ("nib", 0, 180, 4, 6)
    assert [10, 19] in found["sees"] and [10, 21] in found["sneak"]
    assert table.watch(HOST, "nib") == found


def test_a_figure_the_party_does_not_see_a_hero_or_nobody_is_not_in_sight(table):
    for fid in ("grand-pie", "roman", "nobody", ""):
        with pytest.raises(Refused, match="Not in sight.") as refused:
            table.watch(HOST, fid)
        assert refused.value.status == 404


def test_a_player_without_a_seat_may_not_read_it(table):
    with pytest.raises(Refused) as refused:
        table.watch(NOBODY, "nib")
    assert refused.value.status == 403
