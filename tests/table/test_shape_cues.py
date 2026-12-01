"""What the screens get of a cone or a cube (docs/heroes.md section 8): the hero's turn-bar entry carries the shape
and, for each foe it can be aimed at now, the squares it would cover; the cast's attack cue carries the squares it
covered; a figure Thunderwave pushes walks its path with `pushed: true`."""

from game.state.model import Fight
from game.state.view import snapshot
from tests.rules.boards import Dice
from tests.rules.test_spell_fixes import _caster
from tests.table.real_world import real_content, real_stage

FLOOR = {"open": True, "why": "", "busy": None}
AWAY = (40, 30)


def stage_at(rng, **at):
    stage = real_stage(rng, heroes={"roman": "Y24", "nina": "B2"})
    game = stage.game
    _caster(game, "roman", 1, "burning-hands", "thunderwave")
    for n, fid in enumerate(("nina", "nib", "gorp", "folio", "maple", "grand-pie")):
        game.figures[fid].cell = at.get(fid.replace("-", "_"), (AWAY[0] + n, AWAY[1]))
    for fid in ("nib", "gorp", "nina"):
        game.figures[fid].hp = game.figures[fid].max_hp = 30
    game.fight = Fight(order=["roman", "nina", "nib", "gorp"], move_left=6)
    return stage


def entry_of(stage, sid: str) -> dict:
    state = snapshot(stage.game, real_content(), FLOOR, ())
    roman = next(f for f in state["figures"] if f["id"] == "roman")
    return next(a for a in roman["attacks"] if a["id"] == sid)


def test_the_turn_bar_entry_has_the_shape_and_the_squares_for_each_foe_in_reach():
    stage = stage_at(Dice(), nib=(27, 23), gorp=(30, 23))
    cone = entry_of(stage, "burning-hands")
    assert cone["shape"] == {"kind": "cone", "size": 3} and cone["aim"] == "foe"
    assert list(cone["areas"]) == ["nib"]  # Gorp is 6 squares away
    assert sorted(cone["areas"]["nib"]) == sorted(
        [[25, 23], [26, 22], [26, 23], [26, 24], [27, 22], [27, 23], [27, 24]]
    )
    cube = entry_of(stage, "thunderwave")
    assert cube["shape"] == {"kind": "cube", "size": 3} and len(cube["areas"]["nib"]) == 9
    assert "shape" not in entry_of(stage, "magic-missile")


def test_a_foe_out_of_sight_has_no_area():
    stage = stage_at(Dice(), nib=(21, 23), gorp=(26, 23))
    assert list(entry_of(stage, "burning-hands")["areas"]) == ["gorp"]


def test_the_attack_cue_carries_the_area_and_a_push_is_a_walk_cue_with_pushed():
    stage = stage_at(Dice(3, 3, 2, 2), nib=(25, 23), gorp=(27, 23))
    stage.attack("roman", "nib", "thunderwave")
    events = stage.take()
    cue = next(e for e in events if e.get("cue") == "attack")
    assert cue["use"] == "spell" and len(cue["area"]) == 9 and [25, 23] in cue["area"]
    walks = [e for e in events if e.get("cue") == "walk"]
    assert [(w["who"], w["path"], w["pushed"]) for w in walks] == [
        ("gorp", [[27, 23], [28, 23], [29, 23]], True),
        ("nib", [[25, 23], [26, 23], [27, 23]], True),
    ]
    nib = next(f for f in walks[-1]["state"]["figures"] if f["id"] == "nib")
    assert nib["cell"] == [27, 23]


def test_the_sheet_says_a_15_ft_cone_and_a_15_ft_cube():
    stage = stage_at(Dice(), nib=(27, 23))
    state = snapshot(stage.game, real_content(), FLOOR, ())
    roman = next(f for f in state["figures"] if f["id"] == "roman")
    notes = {a["id"]: a.get("notes", "") for a in roman["sheet"]["attacks"]}
    assert "15-ft cone" in notes["burning-hands"] and "15-ft cube" in notes["thunderwave"]


def test_a_friend_caught_in_the_cone_saves_on_a_roll_beat_marked_friendly():
    stage = stage_at(Dice(3, 3, 3, 2, 2), nina=(26, 24), nib=(27, 23))
    stage.attack("roman", "nib", "burning-hands")
    rolls = {e["who"]: e for e in stage.take() if e.get("kind") == "roll" and e.get("what") == "save"}
    assert rolls["nina"]["friendly"] is True
    assert "friendly" not in rolls["nib"]
