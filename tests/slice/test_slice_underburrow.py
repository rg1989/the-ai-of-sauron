"""The first slice, part two (tests/slice/test_slice.py): the Underburrow after the well, the toll gate and the
kobolds who see the party."""

from game.rules import sight
from game.rules.grid import distance, parse_cell
from tests.slice.slice_play import beats, figures_of


def test_gorp_who_fled_down_the_well_attacks_the_party_there_after_the_toll_gate(played):
    """play-1 finding 4: a hostile in the Underburrow never attacked heroes inside its sight."""
    arrived = beats(played, after="hired")
    scene_off = next(i for i, b in enumerate(arrived) if b["kind"] == "cutscene" and not b["on"])
    turn = next(b for b in arrived[scene_off:] if b.get("cue") == "turn")
    assert turn["who"] == "gorp" and turn["state"]["zone"] == "underburrow"


def test_the_party_travels_together_with_folio_and_the_hired_guide_to_the_ladder(played):
    travel = next(b for b in beats(played, after="hired") if b.get("cue") == "travel")
    assert set(travel["who"]) == {"roman", "nina", "folio", "pip"}
    here = figures_of(travel)
    assert travel["state"]["zone"] == "underburrow"
    ladder = parse_cell("D10")
    assert all(distance(here[k]["cell"], ladder) <= 3 for k in ("roman", "nina", "folio", "pip"))


def test_the_toll_gate_plays_with_its_kobolds_near_the_party_and_they_walk_back(played):
    arrived = beats(played, after="hired")
    on = next(b for b in arrived if b["kind"] == "cutscene" and b["on"])
    assert on["id"] == "toll-gate"
    lines = [b for b in arrived if b["kind"] == "line" and b["by"] in ("snikk", "fizzwick", "nubbin")]
    assert [b["by"] for b in lines] == ["snikk", "fizzwick", "nubbin"]
    for line in lines:
        here = figures_of(line)
        assert {"roman", "nina"} <= set(here)
        assert all(distance(here[k]["cell"], here["roman"]["cell"]) <= 8 for k in ("snikk", "fizzwick", "nubbin"))
    game = played.table.game
    assert game.figures["snikk"].cell == parse_cell("V20") and "toll-gate" in game.played


def test_in_the_tower_the_heroes_see_the_room_and_nib_and_gorp_are_unseen(played):
    opening = [b for b in beats(played, until="begun") if "state" in b and b["state"]["phase"] == "play"]
    assert opening
    for beat in opening:
        assert {"nib", "gorp"}.isdisjoint(figures_of(beat))
    fog = opening[-1]["state"]["map"]["fog"]
    zone = played.table.content.zones["thimblewick"]
    seen = sight.cells_of(fog["seen"], zone.width, zone.height)
    assert parse_cell("K11") in seen and parse_cell("K18") not in seen


def test_the_walk_into_their_sight_stops_at_its_edge_and_the_kobolds_act_first(played):
    started = beats(played, after="roman walked", until="fight")
    walk = next(b for b in started if b.get("cue") == "walk")
    moves = walk.get("moves") or [{"who": walk["who"], "path": walk["path"]}]
    nina = next(m for m in moves if m["who"] == "nina")
    assert nina["path"][-1] != [11, 19]  # stopped short of where the player clicked
    end = tuple(nina["path"][-1])
    kobolds = figures_of(walk)
    assert min(distance(end, tuple(kobolds[k]["cell"])) for k in ("nib", "gorp")) <= 4
    turn = next(b for b in started if b.get("cue") == "turn")
    assert turn["state"]["fight"]["order"][0] in ("nib", "gorp")


def test_the_toll_kobolds_walk_up_together_in_one_beat_and_back_together(played):
    arrived = beats(played, after="hired")
    on = next(i for i, b in enumerate(arrived) if b["kind"] == "cutscene" and b["on"])
    off = next(i for i, b in enumerate(arrived) if b["kind"] == "cutscene" and not b["on"])
    walks = [b for b in arrived[on:off] if b.get("cue") == "walk"]
    assert all(b.get("moves") for b in walks[:2])
    together = [sorted(m["who"] for m in b["moves"]) for b in walks]
    assert together[:2] == [["fizzwick", "nubbin", "snikk"]] * 2
