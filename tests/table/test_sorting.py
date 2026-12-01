"""Sorting a player's message before the DM (docs/decisions.md section 4): a confident plain walk walks the hero at
once with no DM line; a confident pass on the hero's own turn ends it; anything else goes to the DM."""

from game.rules.grid import distance, parse_cell
from game.table.sorting import read_answers
from tests.table.sorting_tables import (
    NORTH_OF_THIEVES,
    OTHER,
    PASS,
    WALK,
    Sorts,
    close,
    heard,
    says,
    sorting_table,
)

STATUE = "The statue of Thimble the First"  # X22, six squares south of the heroes on the square


def lines(beats) -> list[tuple[str, str]]:
    return [(b["by"], b["text"]) for b in beats if b["kind"] == "line"]


def test_a_confident_walk_walks_the_hero_at_once_with_no_dm_line(tmp_path):
    table, brain, q = sorting_table(tmp_path, Sorts(WALK, STATUE))
    try:
        says(table, "I walk to the statue")
        assert brain.calls == []  # no DM call
        assert distance(table.game.figures["roman"].cell, parse_cell("X22")) <= 1
        beats = heard(q)
        assert lines(beats) == [("roman", "I walk to the statue")]  # the player's own words, nothing more
        walks = [b for b in beats if b.get("cue") == "walk"]
        assert walks and "roman" in str(walks[0])
        assert table.floor.view()["open"] or table.floor.view()["busy"] == "screens"
    finally:
        close(table)


def test_the_ask_is_one_clef_call_with_doing_and_the_named_places_and_figures_here(tmp_path):
    decider = Sorts(OTHER)
    table, _, _ = sorting_table(tmp_path, decider)
    try:
        says(table, "I walk to the statue and bow")
        assert len(decider.calls) == 1
        model, state, questions = decider.calls[0]
        assert model == "clef"
        assert set(questions) == {"doing", "where"}  # the patience judge asks the DM's model (patience_judge.py)
        assert set(questions["doing"]["criteria"]) == {"walk", "pass", "other"}
        where = questions["where"]["criteria"]
        assert where["none"].startswith("no place")
        words = set(where.values())
        assert STATUE in words and "Mayor Hollyhock Butterbun" in words  # a place, a figure the party sees
        assert "Roman" not in words  # never the speaking hero
        assert "Nib" not in words  # out of sight from the square
        assert all(pid == "none" or pid.startswith("p") for pid in where)
        assert "I walk to the statue and bow" in str(state)
    finally:
        close(table)


def test_a_walk_into_sight_of_the_thieves_is_noticed_as_after_a_click(tmp_path):
    table, _, _ = sorting_table(tmp_path, Sorts(WALK, "The old well"), heroes=NORTH_OF_THIEVES, noticed=())
    try:
        says(table, "I walk to the old well")
        fight = table.game.fight
        assert fight is not None and {"roman", "nib", "gorp"} <= set(fight.order)
    finally:
        close(table)


def test_an_unsure_place_goes_to_the_dm(tmp_path):
    table, brain, _ = sorting_table(tmp_path, Sorts(WALK, STATUE, sure=0.6))
    try:
        before = table.game.figures["roman"].cell
        says(table, "go to the big stone fellow")
        assert len(brain.calls) == 1
        assert table.game.figures["roman"].cell == before
    finally:
        close(table)


def test_no_place_goes_to_the_dm(tmp_path):
    table, brain, _ = sorting_table(tmp_path, Sorts(WALK, None))
    try:
        says(table, "go to the big fire where the smith works")
        assert len(brain.calls) == 1
    finally:
        close(table)


def test_an_unsure_walk_goes_to_the_dm(tmp_path):
    table, brain, _ = sorting_table(tmp_path, Sorts({"walk": 0.85, "pass": 0.0, "other": 0.15}, STATUE))
    try:
        says(table, "maybe the statue")
        assert len(brain.calls) == 1
    finally:
        close(table)


def test_anything_else_goes_to_the_dm(tmp_path):
    table, brain, _ = sorting_table(tmp_path, Sorts(OTHER, STATUE))
    try:
        says(table, "I walk to the statue and look at it")
        assert len(brain.calls) == 1
    finally:
        close(table)


def test_a_failed_ask_goes_to_the_dm(tmp_path):
    table, brain, _ = sorting_table(tmp_path, Sorts(None))
    try:
        says(table, "I walk to the statue")
        assert len(brain.calls) == 1
    finally:
        close(table)


def test_no_decider_goes_to_the_dm(tmp_path):
    table, brain, _ = sorting_table(tmp_path, None)
    try:
        says(table, "I walk to the statue")
        assert len(brain.calls) == 1
    finally:
        close(table)


def test_a_refused_walk_goes_to_the_dm(tmp_path):
    """In a fight the hero's walk is its movement and a dash: the far windmill is out of reach."""
    table, brain, _ = sorting_table(tmp_path, Sorts(WALK, "Granny Bramblewick's Windmill"), fight=True)
    try:
        before = table.game.figures["roman"].cell
        says(table, "I walk to the windmill")
        assert len(brain.calls) == 1
        assert table.game.figures["roman"].cell == before
    finally:
        close(table)


def test_a_confident_pass_on_my_turn_in_a_fight_ends_the_turn_without_the_dm(tmp_path):
    table, brain, _ = sorting_table(tmp_path, Sorts(PASS), fight=True)
    try:
        says(table, "I'd rather sit this one out")
        assert brain.calls == []
        assert table.game.fight.current == "nina"
    finally:
        close(table)


def test_a_pass_outside_a_fight_goes_to_the_dm(tmp_path):
    table, brain, _ = sorting_table(tmp_path, Sorts(PASS))
    try:
        says(table, "I'd rather sit this one out")
        assert len(brain.calls) == 1
    finally:
        close(table)


def test_two_names_of_one_square_add_up():
    """Measured: "I head over to the statue": the statue's two names 0.63 and 0.28."""
    goals = {"p0": (23, 21), "p1": (23, 21), "p2": "mayor"}
    words = {"p0": STATUE, "p1": "thimble statue", "p2": "Mayor Hollyhock Butterbun", "none": "no place"}
    answers = {
        "doing": {"probabilities": {"walk": 0.98, "pass": 0.01, "other": 0.01}},
        "where": {"probabilities": {"p0": 0.63, "p1": 0.28, "p2": 0.05, "none": 0.04}},
    }
    found = read_answers(answers, goals, words, False)
    assert found is not None and found.goal == (23, 21) and found.words == STATUE
