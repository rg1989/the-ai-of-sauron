"""Facings and cones in the content (docs/sight-and-sneak.md section 1): a placed person's `facing` and `cone`
(its kind's cone, else 180), its kind's `blindsight`, and the content check of a cone (game/content/check_sight.py).
"""

from dataclasses import replace

from game.content.check_sight import problems
from game.content.load import build_person
from game.table.cast import figure_of_kind, figure_of_person
from tests.table.real_world import real_content

KINDS = {"kobold": {"stats": {"speed": 6}}, "cube": {"blindsight": 12, "cone": 360}}


def person(**more) -> dict:
    return {"id": "nib", "name": "Nib", "kind": "kobold", "zone": "yard", "cell": "K23", "side": "foe", **more}


def test_a_placed_person_faces_its_facing_and_sees_across_its_cone():
    nib = build_person(person(facing=315, cone=120), KINDS, {})
    assert (nib.facing, nib.cone, nib.blindsight) == (315, 120, 0)
    fig = figure_of_person(nib)
    assert (fig.facing, fig.cone, fig.blindsight, fig.sneaking) == (315, 120, 0, False)


def test_without_them_south_and_180_or_the_kinds():
    assert (build_person(person(), KINDS, {}).facing, build_person(person(), KINDS, {}).cone) == (180, 180)
    cube = build_person(person(kind="cube"), KINDS, {})
    assert (cube.cone, cube.blindsight) == (360, 12)


def test_a_newcomer_of_a_kind_takes_the_kinds_cone_and_blindsight():
    fig = figure_of_kind(real_content(), "gelatinous-cube", "jelly", "Jelly", "underburrow", (3, 3), "foe")
    assert (fig.cone, fig.blindsight) == (180, 12)


def test_the_real_foes_face_what_they_watch():
    people = real_content().act.people
    assert people["nib"].facing == 0  # up Well Lane, through the gap in the yard's wall
    assert people["gorp"].facing == 315  # at Nib and the gap past him
    assert people["grand-pie"].facing == 0  # at the tent's way in
    assert problems(real_content()) == []


def test_a_cone_must_be_1_to_360_degrees():
    content = real_content()
    nib = replace(content.act.people["nib"], cone=0)
    gorp = replace(content.act.people["gorp"], cone=400)
    act = replace(content.act, people={**content.act.people, "nib": nib, "gorp": gorp})
    kinds = {**content.kinds, "kobold": {**content.kinds["kobold"], "cone": "wide"}}
    assert problems(replace(content, act=act, kinds=kinds)) == [
        "kind kobold: cone wide is not a number of degrees from 1 to 360",
        "nib: cone 0 is not a number of degrees from 1 to 360",
        "gorp: cone 400 is not a number of degrees from 1 to 360",
    ]
