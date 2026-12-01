"""A hero's pack and the uses of an attack: saved and loaded whole, shown in the snapshot (docs/integration.md 5, 9)."""

from game.state import store
from game.state.model import Attack, Held
from game.state.view import snapshot
from tests.rules.boards import content, figure, game, zone

FLOOR = {"open": True, "why": None, "busy": None}
MISSILE = Attack(
    id="magic-missile", name="magic missile", to_hit=0, damage="3d4+3", range=24, kind="spell", use="spell",
    roll="auto", uses=2,
)  # fmt: skip
STAFF = Attack(id="staff", name="quarterstaff", to_hit=1, damage="1d8-1", use="staff")


def board():
    roman = figure("roman", "A1", attacks=[STAFF, MISSILE], pack=[Held("dagger"), Held("pie", "pie-berry")])
    roman.used = {"magic-missile": 1}
    nib = figure("nib", "B1", side="foe")
    return game([roman, nib]), content(zone(["...."]))


def test_a_new_attack_is_a_plain_attack_at_will():
    assert STAFF.roll == "attack" and STAFF.uses == 0 and STAFF.bonus is False


def test_a_figure_starts_with_an_empty_pack_and_nothing_used():
    nib = figure("nib", "B1", side="foe")
    assert nib.pack == [] and nib.used == {}


def test_the_pack_and_the_uses_are_saved_and_loaded(tmp_path):
    g, _ = board()
    path = tmp_path / "game.json"
    store.save(g, path)
    back = store.load(path)
    roman = back.figures["roman"]
    assert roman.pack == [Held("dagger"), Held("pie", "pie-berry")]
    assert roman.used == {"magic-missile": 1}
    assert roman.attacks[1] == MISSILE


def test_the_snapshot_shows_a_heros_pack_and_attacks_with_uses_left():
    g, c = board()
    c.items["dagger"] = {"name": "dagger", "skin": "dagger-plain"}
    roman = snapshot(g, c, FLOOR, set())["figures"][0]
    assert roman["pack"] == [{"item": "dagger", "skin": "dagger-plain"}, {"item": "pie", "skin": "pie-berry"}]
    staff, missile = (entry for entry in roman["attacks"] if entry["group"] != "common")  # the common moves after
    numbers = {key: staff.pop(key) for key in ("to_hit", "damage", "type", "save", "math", "about")}
    assert numbers["to_hit"] == 1 and numbers["damage"] == "1d8-1" and numbers["about"]
    assert staff == {
        "id": "staff", "name": "quarterstaff", "kind": "melee", "roll": "attack", "use": "staff",
        "reach": 1, "range": 0, "uses": 0, "left": None, "bonus": False,
        "cost": "action", "group": "weapon", "level": 0, "aim": "foe", "title": "quarterstaff",
    }  # fmt: skip
    assert missile["roll"] == "auto" and missile["uses"] == 2 and missile["left"] == 1


def test_a_creature_shows_no_pack_or_attacks():
    g, c = board()
    nib = snapshot(g, c, FLOOR, set())["figures"][1]
    assert "pack" not in nib and "attacks" not in nib
