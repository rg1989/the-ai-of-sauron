"""The act's people speak first, everywhere (game/table/greeting.py; owner, 2026-11-23: "Nobody starts to talk
with me ... it should be like that across the whole campaign"). Once a game, each person the hero meets who has
not spoken is greeted: everyone in sight in the building the hero steps into, else those in sight close by.
Real content: Karnholt (Dorka, Abram and Sabine in The Last Lantern, Luca on the square, the lord at the gate)."""

from game.rules.grid import parse_cell
from game.state.model import Line
from game.table import telling
from game.table.greeting import due, meets
from tests.table.test_kind_worlds_play import karnholt_stage

INSIDE = "J14"  # a floor square of the inn


def at(cell: str, played=("pass-closes",)):
    stage = karnholt_stage()
    stage.game.figures["roman"].cell = parse_cell(cell)
    stage.game.played = list(played)
    return stage.game, stage.content


def test_stepping_into_the_inn_greets_the_people_there_once():
    game, content = at(INSIDE)
    assert due(game, content, "roman")
    place, people = meets(game, content, "roman")
    assert place == "The Last Lantern"
    assert {"Dorka", "Abram Voss", "Lady Sabine"} <= set(people)
    assert meets(game, content, "roman") is None
    assert not due(game, content, "roman")


def test_outside_a_person_close_by_greets_on_the_first_meeting():
    game, content = at("X28")
    assert meets(game, content, "roman") == ("", ["Captain Luca Brandt"])
    assert meets(game, content, "roman") is None


def test_nobody_close_by_is_no_greeting():
    game, content = at("V20")
    assert meets(game, content, "roman") is None


def test_one_who_has_spoken_does_not_greet_the_others_still_do():
    game, content = at(INSIDE)
    game.log.append(Line(1, "dorka", "Dorka", "Shut the door behind you.", "karnholt"))
    place, people = meets(game, content, "roman")
    assert "Dorka" not in people and "Lady Sabine" in people


def test_a_person_a_cutscene_still_brings_on_waits_for_it():
    game, content = at("X6")  # below the lord's gate
    found = meets(game, content, "roman")
    assert found is None or "Lord" not in " ".join(found[1])
    assert "lord" not in game.greeted


def test_a_foe_never_greets():
    game, content = at("AT19")  # beside Henrik at the lych-gate
    found = meets(game, content, "roman")
    assert found is None or "Henrik" not in " ".join(found[1])


def test_no_greeting_in_a_fight():
    game, content = at(INSIDE)
    game.fight = object()
    assert meets(game, content, "roman") is None


def test_the_ask_has_someone_speak_first_and_end_on_something_to_answer():
    ask, plain = telling.greeting("Roman", "The Last Lantern", ["Dorka", "Lady Sabine"])
    assert "Roman has just stepped into The Last Lantern, where Dorka, Lady Sabine are." in ask
    assert "speaks to Roman first" in ask and telling.NO_ACTIONS in ask
    assert plain == []
    outside, _ = telling.greeting("Roman", "", ["Captain Luca Brandt"])
    assert "Roman has just come up to Captain Luca Brandt." in outside
