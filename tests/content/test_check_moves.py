"""The check of a person's story moves and of a cutscene's `in` (game/content/check_moves.py, check_progress.py,
check_board.py): a move's rule is a quest of the act, its zone is built, its cell is free; `in` names a zone of the
act, and a cutscene that plays in a zone has its speakers there by their place, a move or a flee."""

from dataclasses import replace

from game.content import check_board, check_moves, check_progress
from game.rules.grid import parse_cell
from tests.table.act_rules import act_content


def with_moves(*moves):
    content = act_content()
    people = dict(content.act.people)
    people["mayor"] = replace(people["mayor"], moves=tuple(moves))
    return replace(content, act=replace(content.act, people=people))


def move(when=None, zone="underburrow", cell="G9"):
    return {"when": when or {"quest": "pie-panic"}, "zone": zone, "cell": parse_cell(cell)}


def test_a_sound_move_passes():
    assert check_moves.problems(with_moves(move())) == []


def test_an_unknown_quest_an_unbuilt_zone_and_a_bad_rule_are_named():
    assert check_moves.problems(with_moves(move({"quest": "nope"}))) == [
        "mayor: move 1 when quest nope: no quest of the act"
    ]
    assert check_moves.problems(with_moves(move(zone="glimmerwood"))) == [
        "mayor: move 1 goes to glimmerwood, which is not built"
    ]
    assert check_moves.problems(with_moves(move({"pages": 2}))) == [
        'mayor: move 1 when {\'pages\': 2}: give {"quest": "<quest id>"}'
    ]


def test_a_cell_nobody_can_stand_on_or_someone_stands_on_is_named():
    blocked = check_moves.problems(with_moves(move(cell="A1")))
    assert blocked and "mayor (move 1)" in blocked[0]
    taken = check_moves.problems(with_moves(move(cell="V20")))  # Snikk stands there
    assert taken == ["mayor: move 1 ends on V20 in underburrow, where snikk stands"]
    home = check_moves.problems(with_moves(move(zone="thimblewick", cell="K22")))
    assert home == ["mayor: move 1 goes to thimblewick, where the act places them already"]


def test_in_names_a_zone_of_the_act():
    content = act_content()
    scene = content.act.cutscenes[1]
    bad = replace(content, act=replace(content.act, cutscenes=(replace(scene, when={**scene.when, "in": "moon"}),)))
    assert f"cutscene {scene.id}: when in moon: no zone of the act" in check_progress.problems(bad)


def test_a_scene_in_another_zone_needs_its_speakers_there():
    content = act_content()
    scene = next(s for s in content.act.cutscenes if "meet" in s.when)
    moved = replace(scene, when={**scene.when, "in": "underburrow"})
    bad = replace(content, act=replace(content.act, cutscenes=(moved,)))
    speakers = {line["by"] for line in scene.lines} - {"narrator"}
    problems = check_board.cutscene_problems(bad, moved)
    assert any(f"{name} does not stand in underburrow" in p for p in problems for name in speakers)


def test_the_real_invitation_passes_both_checks():
    from game.content.load import load
    from tests.table.real_world import ROOT

    content = load(ROOT, act="the-invitation")
    assert check_moves.problems(content) == []
    assert check_progress.problems(content) == []
    scene = next(s for s in content.act.cutscenes if s.id == "crypt-opens")
    assert check_board.cutscene_problems(content, scene) == []
