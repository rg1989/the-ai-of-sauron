"""Wave 1A state bug-fix behaviour tests: zone-scoped doors_open persistence and snapshot view."""

import json

from game.rules import board, travel
from game.state import store, view
from tests.rules.boards import cell, content, door, figure, game, way, zone


def test_store_round_trips_doors_open_by_zone_and_loads_old_saves(tmp_path):
    g = game([figure("roman", "B1", "hero", zone_id="zone_a")], zone_id="zone_a", zones_open=["zone_a", "zone_b"])
    g.doors_open = [(2, 0)]
    g.doors_open_by_zone = {"zone_b": [(4, 1)]}
    path = tmp_path / "save.json"
    store.save(g, path)
    back = store.load(path)
    assert back.doors_open == [(2, 0)]
    assert back.doors_open_by_zone == {"zone_b": [(4, 1)]}

    # Backwards compatibility: an old save without doors_open_by_zone loads cleanly
    raw = json.loads(path.read_text(encoding="utf-8"))
    del raw["doors_open_by_zone"]
    old_path = tmp_path / "old.json"
    old_path.write_text(json.dumps(raw), encoding="utf-8")
    old = store.load(old_path)
    assert old.doors_open == [(2, 0)]
    assert old.doors_open_by_zone == {}


def test_snapshot_shows_only_current_zones_open_doors_after_travel():
    za = zone(
        ["..+..", "....>"],
        zone_id="zone_a",
        doors=(door("door a", "C1"),),
        exits={"E2": way("zone_b", "To B", arrive="A2", at="E2")},
    )
    zb = zone(
        ["..+..", ">...."],
        zone_id="zone_b",
        doors=(door("door b", "C1"),),
        exits={"A2": way("zone_a", "To A", arrive="E2", at="A2")},
    )
    g = game([figure("roman", "B1", "hero", zone_id="zone_a")], zone_id="zone_a", zones_open=["zone_a", "zone_b"])
    c = content(za, zb)
    board.open_on_the_way(g, za, [cell("B1"), cell("C1"), cell("D1")])
    snap_a = view.snapshot(g, c, {"open": True, "why": None, "busy": None}, ())
    assert snap_a["map"]["doors_open"] == ["C1"]

    travel.party_travel(g, c, "E2")
    snap_b = view.snapshot(g, c, {"open": True, "why": None, "busy": None}, ())
    assert snap_b["map"]["doors_open"] == []
