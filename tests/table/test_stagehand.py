"""The stagehand (docs/integration.md section 2): the only writer of a working copy, recording ordered events.

Lines, walks, checks, fights and turns, travel, cutscenes, emotes, forks and take(). Real content (Thimblewick).
"""

import pytest

from game.content.model import Cutscene
from game.table.stagehand import Refused, Stagehand
from tests.rules.boards import Dice
from tests.table.real_world import ids_in, kinds_of, real_content, real_game, real_stage


def test_a_narrator_line_is_an_event_without_a_state_and_goes_into_the_log():
    stage = real_stage()
    stage.line("narrator", "A crash and a squeal!", "bright")
    assert stage.take() == [
        {"kind": "line", "by": "narrator", "name": "Narrator", "text": "A crash and a squeal!", "mood": "bright"}
    ]
    assert stage.game.log[-1].text == "A crash and a squeal!" and stage.game.log[-1].name == "Narrator"


def test_a_line_by_someone_not_standing_here_is_refused():
    stage = real_stage()
    with pytest.raises(Refused, match="not on the board here"):
        stage.line("snikk", "One copper a step!")
    with pytest.raises(Refused):
        stage.line("scratch", "Hello!")
    assert stage.take() == []


def test_take_returns_the_events_and_clears_them():
    stage = real_stage()
    stage.line("nib", "Unhand that crust!", "squeaky")
    assert len(stage.take()) == 1
    assert stage.take() == []


def test_a_walk_records_the_path_and_the_board_after_it():
    stage = real_stage()
    stage.walk("gorp", "L22")
    [event] = stage.take()
    assert event["kind"] == "cue" and event["cue"] == "walk" and event["who"] == "gorp"
    assert event["path"][0] == [12, 23] and event["path"][-1] == [11, 21]
    gorp = next(f for f in event["state"]["figures"] if f["id"] == "gorp")
    assert gorp["cell"] == [11, 21]


def test_a_hero_walk_outside_a_fight_brings_the_followers_along():
    stage = real_stage()
    stage.walk("roman", "T22")
    events = stage.take()
    assert len(events) == 1 and events[0]["cue"] == "walk" and "who" not in events[0]
    assert [m["who"] for m in events[0]["moves"]] == ["roman", "folio"]  # one beat: they walk together


def test_a_refused_walk_changes_nothing_and_records_nothing():
    stage = real_stage()
    with pytest.raises(Refused, match="already there"):
        stage.walk("roman", "L23")
    assert stage.take() == []


def test_in_a_fight_a_hero_may_dash_and_the_walk_says_so():
    stage = real_stage(Dice(20, 1, 1, 1))
    stage.start_fight(["nib", "gorp"])
    stage.take()
    assert stage.game.fight.current == "roman"
    stage.game.fight.disengaged = ["roman"]  # no free swing from Nib as Roman leaves (game/rules/opportunity.py)
    stage.walk("roman", "E28", dash=True)
    [event] = stage.take()
    assert event["dash"] is True and stage.game.fight.action_used is True


def test_a_check_is_a_roll_event_and_gives_the_result_line():
    stage = real_stage(Dice(10))
    text = stage.check("nina", "persuasion", 12, "talk Nib out of a pie")
    assert text == "Nina persuasion 15 vs DC 12: success."
    [roll] = stage.take()
    assert roll == {
        "kind": "roll", "who": "nina", "what": "check", "label": "Nina: persuasion (talk Nib out of a pie)",
        "dice": [10], "bonus": 5, "total": 15, "against": "DC 12", "ok": True, "crit": False, "damage": None,
    }  # fmt: skip


def test_a_check_of_an_unknown_skill_is_refused():
    stage = real_stage(Dice())
    with pytest.raises(Refused, match="not a skill"):
        stage.check("nina", "pie eating", 12, "eat")


def test_a_fight_starts_with_a_turn_event_and_every_standing_hero_of_the_zone():
    stage = real_stage(Dice(5, 18, 10, 2))
    stage.start_fight(["nib", "gorp"])
    [event] = stage.take()
    assert event["cue"] == "turn" and event["who"] == "nina"
    assert event["state"]["fight"]["order"] == ["nina", "nib", "roman", "gorp"]
    assert stage.game.noticed == ["pie-thieves"]


def test_a_fight_cannot_start_twice():
    stage = real_stage(Dice(5, 18, 10, 2))
    stage.start_fight(["nib"])
    with pytest.raises(Refused, match="already"):
        stage.start_fight(["gorp"])


def test_end_turn_passes_the_turn_and_finish_fight_ends_it():
    stage = real_stage(Dice(5, 18, 10, 2))
    stage.start_fight(["nib", "gorp"])
    stage.end_turn()
    stage.finish_fight()
    events = stage.take()
    assert kinds_of(events) == ["turn", "turn", "fight_over"]
    assert events[1]["who"] == "nib" and events[2]["state"]["fight"] is None


def test_the_party_travels_down_the_well_together():
    stage = real_stage(heroes={"roman": "J24", "nina": "I24"})
    stage.travel("J26")
    [event] = stage.take()
    assert event["cue"] == "travel" and event["who"] == ["roman", "nina", "folio"]
    assert event["exit"] == [9, 25] and event["to"] == "underburrow"
    assert event["state"]["zone"] == "underburrow"
    assert {"roman", "nina", "folio"} <= set(ids_in(event))


def test_travel_through_a_closed_way_is_refused():
    stage = real_stage()
    with pytest.raises(Refused, match="edge of the page"):
        stage.travel("AB1")


def test_an_emote_is_a_cue_and_an_unknown_one_is_refused():
    stage = real_stage()
    stage.emote("nib", "laugh")
    assert stage.take() == [{"kind": "cue", "cue": "emote", "who": "nib", "emote": "laugh"}]
    with pytest.raises(Refused, match="cannot"):
        stage.emote("nib", "moonwalk")


def test_a_cutscene_goes_on_and_off_and_is_played_once():
    stage = real_stage()
    scene = next(c for c in real_content().act.cutscenes if c.id == "toll-gate")
    assert isinstance(scene, Cutscene)
    stage.cutscene(True, scene)
    stage.cutscene(False, scene)
    on, off = stage.take()
    assert on["kind"] == "cutscene" and on["on"] is True and on["title"] == scene.title
    assert on["backdrop"].startswith("/art/") and on["state"]["cutscene"] == "toll-gate"
    assert off["on"] is False and off["state"]["cutscene"] is None
    assert stage.game.played == ["toll-gate"]


def test_a_toast_changes_nothing():
    stage = real_stage()
    stage.toast("The DM lost the thread. Say that again.")
    assert stage.take() == [{"kind": "toast", "text": "The DM lost the thread. Say that again."}]


def test_a_fork_is_its_own_copy_until_it_is_adopted():
    stage = real_stage()
    stage.line("narrator", "First.")
    trial = stage.fork()
    trial.walk("gorp", "L22")
    assert stage.game.figures["gorp"].cell == (12, 23)
    assert len(stage.events) == 1 and len(trial.events) == 2
    stage.adopt(trial)
    assert stage.game.figures["gorp"].cell == (11, 21) and len(stage.events) == 2


def test_the_snapshot_comes_from_the_callable_it_is_given():
    seen = []

    def view(game):
        seen.append(game.v)
        return {"v": game.v}

    stage = Stagehand(real_game(), real_content(), None, view)
    stage.walk("gorp", "L22")
    assert stage.take()[0]["state"] == {"v": 0} and seen == [0]


def test_a_down_heros_turn_passed_over_is_said_on_the_board():
    # play-3 hand [212]-[215]: Roman at 0 HP was skipped from round 1 to round 2 with no sign on either screen
    from game.state.model import Fight

    stage = real_stage()
    roman = stage.game.figures["roman"]
    roman.hp, roman.down = 0, True
    stage.game.fight = Fight(order=["nina", "roman", "nib"], move_left=7)
    stage.end_turn()
    events = stage.take()
    said = [e["text"] for e in events if e["kind"] == "line"]
    assert said == ["Roman is down, knocked silly, and misses the turn."]
    assert stage.game.fight.current == "nib"
