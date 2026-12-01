"""The first slice, end to end on the real content (docs/SPEC.md section 13, docs/acceptance.md): two players (the
host on this Mac and a guest) drive the table through table.command, with a FakeBrain and a fixed rng.

The lobby and Begin (prologue, opening, the great sneeze in the tower); both walk to Well Lane (the tower door
opens); the pie thieves notice them and fight; turns (a say that does nothing, End turn, "I pass my turn", the
wrong seat); hits that drop pies, a catch that bursts into pages; the last kobold flees down the well; a hired
guide; the party travels down the well together; the toll-gate cutscene at the ladder. The play runs once (a
session fixture, tests/slice/conftest.py); each test looks at one promise. The Underburrow: test_slice_underburrow.py.
"""

from game.rules.grid import distance, parse_cell
from tests.slice.slice_play import beats, figures_of


def test_every_line_is_by_the_narrator_or_someone_standing_in_that_beats_board(played):
    lines = [b for b in beats(played) if b["kind"] == "line"]
    assert len(lines) >= 15
    for line in lines:
        assert line["by"] == "narrator" or line["by"] in figures_of(line), line


def test_both_screens_saw_the_same_beats_in_the_same_order(played):
    guest = played.screens.beats["guest"]
    host = [b for b in played.screens.beats["host"] if b["seq"] >= guest[0]["seq"]]
    assert [b["seq"] for b in host] == [b["seq"] for b in guest]
    assert [b.get("v") for b in host] == [b.get("v") for b in guest]
    seqs = [b["seq"] for b in host]
    assert seqs == sorted(seqs) and len(set(seqs)) == len(seqs)


def test_snapshot_versions_never_go_back_and_both_screens_agree_on_each_moment(played):
    from tools.playthrough import checks

    host, guest = played.screens.beats["host"], played.screens.beats["guest"]
    versions = [b["state"]["v"] for b in host if "state" in b]
    assert versions == sorted(versions)
    assert checks.all_checks(host, guest) == []


def test_begin_plays_the_prologue_and_the_great_sneeze_with_the_professor_and_folio_in_the_tower(played):
    opening = beats(played, until="begun")
    shown = [b["id"] for b in opening if b["kind"] == "cutscene" and b["on"]]
    assert shown == ["intro", "intro", "great-sneeze"]  # the prologue's still, the opening's, then the scene
    sneeze = [b for b in opening if b["kind"] == "line" and b["by"] in ("professor", "folio")]
    assert [b["by"] for b in sneeze] == ["professor", "folio", "professor"]
    tower = played.table.content.zones["thimblewick"]
    for line in sneeze:
        here = figures_of(line)
        assert {"roman", "nina", "professor", "folio"} <= set(here)
        assert all(distance(here[k]["cell"], parse_cell("J11")) <= 4 for k in ("roman", "nina", "professor", "folio"))
    assert tower.name == "Thimblewick"


def test_the_walk_out_of_the_tower_opens_its_door_and_starts_no_fight(played):
    walked = beats(played, after="begun", until="roman walked")
    states = [b["state"] for b in walked if "state" in b]
    assert "I15" in states[-1]["map"]["doors_open"]
    assert all(s["fight"] is None for s in states)


def test_the_pie_thieves_notice_and_the_fight_takes_both_heroes(played):
    started = beats(played, after="roman walked", until="fight")
    turn = next(b for b in started if b.get("cue") == "turn")
    assert {"roman", "nina", "nib", "gorp"} <= set(turn["state"]["fight"]["order"])


def test_a_say_on_my_turn_that_does_nothing_leaves_it_mine_and_end_turn_ends_it(played):
    assert played.marks["still mine"] is True
    assert played.marks["ended"] is True


def test_a_say_from_the_wrong_seat_is_refused_with_whose_turn_it_is(played):
    refused = played.refusals["wrong seat"]
    hero = played.table.game.figures[played.marks["looked hero"]].name
    assert (refused.status, refused.reason) == (409, f"It is {hero}'s turn.")


def test_i_pass_my_turn_ends_it_without_asking_the_dm(played):
    assert played.marks["passed"] is True
    assert played.marks["pass calls"] == []


def test_a_hit_on_nib_drops_a_pie_on_his_square(played):
    fight = beats(played, after="fight", until="fight over")
    hit = next(i for i, b in enumerate(fight) if b.get("cue") == "hit" and b["who"] == "nib")
    drop = fight[hit + 1]
    assert drop.get("cue") == "drop" and drop["who"] == "nib"
    lying = next(g for g in drop["state"]["ground"] if g["id"] == drop["item"])
    assert lying["item"] == "pie" and lying["cell"] == figures_of(fight[hit])["nib"]["cell"]


def test_a_kill_bursts_nib_into_his_page(played):
    fight = beats(played, after="fight", until="fight over")
    burst = next(b for b in fight if b.get("cue") == "burst")
    assert burst["who"] == "nib" and "nib" not in figures_of(burst)
    assert burst["state"]["pages"] == ["kobold"]


def test_the_last_kobold_flees_to_the_well_and_stands_in_the_underburrow(played):
    fight = beats(played, after="fight", until="fight over")
    flee = next(b for b in fight if b.get("cue") == "flee")
    assert flee["who"] == "gorp" and flee["path"][-1] == list(parse_cell("J24"))
    assert "gorp" not in figures_of(flee)
    assert played.table.game.figures["gorp"].zone == "underburrow"


def test_the_fight_ends_and_no_snapshot_outside_it_has_a_fight(played):
    over = next(b for b in beats(played) if b.get("what") == "fight_over")
    scene_off = next(b for b in beats(played, after="hired") if b["kind"] == "cutscene" and not b["on"])
    for beat in beats(played):
        if "state" not in beat:
            continue
        if beat["seq"] <= played.marks["roman walked"] or over["seq"] <= beat["seq"] <= scene_off["seq"]:
            assert beat["state"]["fight"] is None, beat["seq"]
