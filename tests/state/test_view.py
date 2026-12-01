import json

from game.rules.attack import resolve
from game.state.model import Fight, GroundItem, Held, Seat
from game.state.view import snapshot
from tests.rules.boards import Dice, content, door, figure, game, pies, zone

FLOOR = {"open": False, "why": "The DM is thinking.", "busy": "dm"}


def table():
    lane = zone(["......", "......", "##+###"], zone_id="thimblewick", doors=[door("the door", "C3")], blocked=["F1"])
    burrow = zone(["...."], zone_id="underburrow")
    figures = [
        figure("roman", "A1", zone_id="thimblewick", speed=7),
        figure("nina", "B1", zone_id="thimblewick"),
        figure("nib", "D2", side="foe", zone_id="thimblewick", holds={"right": Held("pie"), "left": Held("pie", "x")}),
        figure("gorp", "E2", side="foe", zone_id="thimblewick", status="caught"),
        figure("snikk", "A1", side="neutral", zone_id="underburrow"),
    ]
    g = game(figures, zone_id="thimblewick", zones_open=["thimblewick", "underburrow"])
    g.v, g.seq, g.host = 812, 214, "host"
    g.seats = [
        Seat(id=1, hero="roman", owner="host", owner_name="Roman"),
        Seat(id=2, hero="nina", owner="c-7f3a", owner_name="Nina"),
    ]
    g.ground = [
        GroundItem(id="g3", item="pie", zone="thimblewick", cell=(3, 1)),
        GroundItem(id="g4", item="pie", zone="underburrow", cell=(0, 0)),
    ]
    g.doors_open = [(2, 2)]
    g.pages = ["kobold"]
    return g, content(lane, burrow)


def test_the_snapshot_has_the_contract_fields():
    g, c = table()
    snap = snapshot(g, c, FLOOR, {"host", "c-7f3a"})
    assert snap["v"] == 812 and snap["seq"] == 214 and snap["game"] == "g-test"
    assert snap["phase"] == "play" and snap["world"] == "dappled-downs" and snap["act"] == "runaway-bestiary"
    assert snap["zone"] == "thimblewick" and snap["zones_open"] == ["thimblewick", "underburrow"]
    assert snap["host"] == "host"
    assert snap["floor"] == FLOOR
    assert snap["cutscene"] is None and snap["pages"] == ["kobold"]
    assert snap["fight"] is None
    json.dumps(snap)


def test_only_the_figures_standing_on_the_party_zone_are_sent():
    g, c = table()
    snap = snapshot(g, c, FLOOR, set())
    assert [f["id"] for f in snap["figures"]] == ["roman", "nina", "nib"]
    nib = snap["figures"][2]
    assert nib["cell"] == [3, 1]
    assert nib["holds"] == {"right": {"item": "pie", "skin": "pie-berry"}, "left": {"item": "pie", "skin": "x"}}
    assert set(nib) == {
        "id",
        "sight",
        "name",
        "kind",
        "model",
        "zone",
        "cell",
        "facing",
        "side",
        "hp",
        "max_hp",
        "ac",
        "holds",
        "wears",
        "status",
        "seat",
        "follows",
        "posted",
        "inspired",
        "effects",
        "concentrating",
        "feels",
        "marks",
    }
    assert snap["figures"][0]["seat"] == 1


def test_ground_items_of_the_party_zone_with_their_skin():
    g, c = table()
    snap = snapshot(g, c, FLOOR, set())
    assert snap["ground"] == [{"id": "g3", "item": "pie", "skin": "pie-berry", "zone": "thimblewick", "cell": [3, 1]}]


def test_seats_are_played_by_their_owner_when_online_else_by_the_host():
    g, c = table()
    seats = snapshot(g, c, FLOOR, {"host"})["seats"]
    assert seats[0] == {
        "id": 1,
        "hero": "roman",
        "owner": "host",
        "owner_name": "Roman",
        "online": True,
        "played_by": "host",
        "mood": "calm",  # the DM's patience with its player (game/rules/patience.py)
        "jinx": 0,
    }
    assert seats[1]["online"] is False and seats[1]["played_by"] == "host"
    seats = snapshot(g, c, FLOOR, {"host", "c-7f3a"})["seats"]
    assert seats[1]["online"] is True and seats[1]["played_by"] == "c-7f3a"


def test_the_fight_says_whose_turn_and_their_speed():
    g, c = table()
    g.fight = Fight(order=["roman", "nib", "nina"], round=1, at=0, move_left=7, inits={"roman": 15})
    fight = snapshot(g, c, FLOOR, set())["fight"]
    assert fight == {
        "round": 1,
        "order": ["roman", "nib", "nina"],
        "at": 0,
        "current": "roman",
        "action_used": False,
        "bonus_used": False,
        "move_left": 7,
        "speed": 7,
    }


def test_the_map_lists_open_doors_by_name_and_blocked_squares():
    g, c = table()
    g.doors_open.append((5, 5))  # a door square of no door here
    shown = snapshot(g, c, FLOOR, set())["map"]
    assert {k: shown[k] for k in ("zone", "doors_open", "blocked")} == {
        "zone": "thimblewick",
        "doors_open": ["C3"],
        "blocked": [[5, 0]],
    }
    assert set(shown["fog"]) == {"seen", "known"}


def test_a_caught_creature_stands_in_the_snapshots_of_its_hit_and_drops_and_leaves_at_its_catch():
    nib = figure("nib", "C2", side="foe", holds=pies(), hp=5, max_hp=5)
    g = game([figure("roman", "B2"), nib])
    c = content(zone(["......"] * 4))
    states = []
    resolve(g, c, "roman", "nib", "staff", Dice(15, 4), on_event=lambda e: states.append(snapshot(g, c, FLOOR, [])))
    assert [[f["id"] for f in s["figures"]] for s in states] == [["roman", "nib"]] * 3 + [["roman"]]
    assert [[x["id"] for x in s["ground"]] for s in states] == [[], ["g1"], ["g1", "g2"], ["g1", "g2"]]
    assert [sorted(s["figures"][1]["holds"]) for s in states[:3]] == [["left", "right"], ["left"], []]
    assert all(f["status"] == "here" for s in states for f in s["figures"])
