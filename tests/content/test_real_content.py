"""The real content loads and keeps every promise (the server runs the same check at start)."""

from pathlib import Path

import pytest

from game.content.check import check
from game.content.load import load
from game.rules.grid import cell_name

REPO = Path(__file__).resolve().parents[2]
HAS_ART = (REPO / "art" / "models").is_dir() and (REPO / "data" / "kokoro" / "voices-v1.0.bin").is_file()


@pytest.fixture(scope="module")
def content():
    return load(REPO / "content")


@pytest.mark.skipif(not HAS_ART, reason="art/ and data/kokoro/ are not on this machine (git-ignored)")
def test_the_real_content_has_no_problems(content):
    assert check(content, REPO) == []


def test_the_slice_zones_are_built_and_the_others_are_closed(content):
    assert sorted(content.zones) == ["thimblewick", "underburrow"]
    closed = [way for zone in content.zones.values() for way in zone.exits.values() if way.closed]
    assert {way.zone for way in closed} == {"glimmerwood", "snoozeberry-peak"}


def test_the_old_well_blocks_and_hides_and_its_exit_links_to_the_ladder(content):
    thimblewick, underburrow = content.zones["thimblewick"], content.zones["underburrow"]
    well = {(9, 24), (9, 25), (9, 26)}
    assert well <= thimblewick.blocked and well <= thimblewick.hides
    down = thimblewick.exits[(9, 25)]
    assert down.zone == "underburrow" and cell_name(down.arrive) == "D10"
    assert cell_name(underburrow.exits[down.arrive].arrive) == "J26"


def test_nib_holds_a_pie_in_each_hand_and_gorp_one_with_the_basket_in_his_looks(content):
    nib, gorp = content.act.people["nib"], content.act.people["gorp"]
    assert nib.holds == {"right": {"item": "pie"}, "left": {"item": "pie"}}
    assert gorp.holds == {"right": {"item": "pie"}} and "basket of pies" in gorp.looks


def test_both_pie_thieves_flee_down_the_well_to_beside_the_pie_pile(content):
    for thief in ("nib", "gorp"):
        rule = content.act.people[thief].flees
        assert (rule["when"], cell_name(rule["to"]), cell_name(rule["exit"])) == ("alone", "J24", "J26")
        assert rule["then"] == {"zone": "underburrow", "cell": (6, 8)}


def test_folio_flies_with_the_party_from_beside_the_lectern(content):
    folio = content.act.people["folio"]
    assert folio.follows == "party" and content.figures[folio.model]["moves"] == "fly"
    assert content.act.companion == "folio" and cell_name(folio.cell) == "H10"


def test_the_toll_kobolds_meet_visitors_at_the_ladder_and_walk_back_to_their_posts(content):
    scene = next(scene for scene in content.act.cutscenes if scene.id == "toll-gate")
    assert scene.when == {"enter": "underburrow"}
    posts = {person: cell_name(content.act.people[person].cell) for person in ("snikk", "fizzwick", "nubbin")}
    assert {step["who"]: cell_name(step["walk"]) for step in scene.after} == posts
    assert all(abs(step["cell"][0] - 3) <= 4 and abs(step["cell"][1] - 8) <= 3 for step in scene.stage)


def test_no_text_anywhere_mentions_sunglasses_or_a_pigeon():
    for path in (REPO / "content").rglob("*.json"):
        text = path.read_text().lower()
        assert "sunglasses" not in text and "pigeon" not in text, path


def test_kobolds_claw(content):
    assert [attack["use"] for attack in content.kinds["kobold"]["stats"]["attacks"]] == ["claws"]
    assert "pack tactics" in content.kinds["kobold"]["traits"] and content.kinds["kobold"]["spawnable"]
    assert [key for key, kind in content.kinds.items() if kind.get("spawnable")] == ["kobold"]


def test_nibs_looks_has_the_goggles_his_model_wears(content):
    assert "goggles" in content.act.people["nib"].looks


def test_gorp_cuts_the_pie_baked_onto_his_palm_out_of_his_mesh(content):
    hide = content.figures["runaway-bestiary/gorp"]["hide"]
    assert len(hide) == 1 and hide[0]["radius"] > 0


def test_no_built_zone_has_a_chest(content):
    for zone in content.zones.values():
        assert not any("$" in row for row in zone.rows), zone.id
        assert "chest" not in zone.legend.values(), zone.id


@pytest.mark.parametrize("hero", ["nina", "vex-brimbuckle", "sister-marigold-sunbeam"])
def test_armour_a_model_does_not_draw_is_not_worn_on_it(content, hero):
    sheet = content.heroes[hero]
    assert sheet["wears"] == {} and content.items[sheet["armor"]]["use"] == "armor"


def test_the_things_the_story_asks_for_can_be_had(content):
    people = content.act.people
    assert "shiny-button" in people["mayor"].stock
    held = {entry["item"] for entry in people["wobbler"].holds.values()}
    assert held == {"bottle-cap-crown", "lift-crank"}
