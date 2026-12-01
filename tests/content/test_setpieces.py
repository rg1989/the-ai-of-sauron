"""The squares under a zone's 3D sets: the footprint rule shared with the board (docs: content-slice e.3)."""

import json

from game.content import setpieces


def test_a_small_piece_covers_the_one_square_its_middle_is_in():
    piece = {"at": [3.5, 3.5], "size": [0.8, 0.8], "turn": 0}
    assert setpieces.cells_under(piece) == [(3, 3)]


def test_a_two_square_piece_on_a_corner_covers_four_squares():
    piece = {"at": [3, 3], "size": [1.6, 1.6], "turn": 0}
    assert setpieces.cells_under(piece) == [(2, 2), (3, 2), (2, 3), (3, 3)]


def test_a_turned_piece_lies_the_other_way():
    long_piece = {"at": [5.5, 5.5], "size": [3.0, 0.8], "turn": 0}
    turned = {**long_piece, "turn": 90}
    assert setpieces.cells_under(long_piece) == [(4, 5), (5, 5), (6, 5)]
    assert setpieces.cells_under(turned) == [(5, 4), (5, 5), (5, 6)]


def test_a_footprint_is_the_set_size_in_metres_times_the_squares_in_a_metre_and_the_scale():
    entry = {"set": "well", "at": [9.5, 25.6], "scale": 2}
    piece = setpieces.footprint_of(entry, {"size": [1.4, 2.0]})
    assert piece["size"] == [1.4 * setpieces.METRE * 2, 2.0 * setpieces.METRE * 2]
    assert piece["at"] == [9.5, 25.6] and piece["turn"] == 0


def test_the_old_well_covers_three_squares_of_well_lane():
    piece = setpieces.footprint_of({"set": "well", "at": [9.5, 25.6]}, {"size": [1.4, 2.0]})
    assert setpieces.cells_under(piece) == [(9, 24), (9, 25), (9, 26)]


def test_a_set_blocks_unless_it_says_it_does_not_and_hides_only_when_it_says_so():
    assert setpieces.blocks({}) and not setpieces.blocks({"blocks": False})
    assert setpieces.hides({"hides": True}) and not setpieces.hides({}) and not setpieces.hides({"hides": "yes"})


def test_squares_of_a_zone_sort_blocking_hiding_and_every_square_under_a_set():
    sets = {
        "cart": {"size": [0.8, 0.8]},
        "veg": {"size": [0.8, 0.8], "blocks": False},
        "booth": {"size": [0.8, 0.8], "hides": True},
    }
    models = [
        {"set": "cart", "at": [1.5, 1.5]},
        {"set": "veg", "at": [2.5, 1.5]},
        {"set": "booth", "at": [3.5, 1.5]},
        {"set": "cart", "at": [9.5, 1.5]},  # off the map: left out
    ]
    squares = setpieces.squares_of(models, sets, width=5, height=3)
    assert squares.blocked == frozenset({(1, 1), (3, 1)})
    assert squares.hides == frozenset({(3, 1)})
    assert squares.under == frozenset({(1, 1), (2, 1), (3, 1)})


def test_a_set_with_no_file_blocks_nothing_here_the_check_reports_it():
    squares = setpieces.squares_of([{"set": "ghost", "at": [1.5, 1.5]}], {}, width=4, height=4)
    assert squares.blocked == frozenset() and squares.under == frozenset()


def test_set_ids_lists_each_set_a_zone_places_once_in_order():
    diorama = {
        "models": [{"set": "b", "at": [0, 0]}, {"set": "a", "at": [0, 0]}, {"set": "b", "at": [1, 1]}],
        "tiles3d": {"bookshelf": [{"set": "c"}, {"model": "props/x.gltf"}], "bed": {"run": {"model": "y"}}},
    }
    assert setpieces.set_ids(diorama) == ["b", "a", "c"]


def test_load_sets_reads_every_set_file_by_its_id(tmp_path):
    (tmp_path / "well.json").write_text(json.dumps({"id": "well", "size": [1, 1]}))
    (tmp_path / "notes.txt").write_text("not a set")
    assert setpieces.load_sets(tmp_path) == {"well": {"id": "well", "size": [1, 1]}}
