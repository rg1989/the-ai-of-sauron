"""Jealousy for someone else's sake (docs/notes/last-look.md piece 7): a person's romance may say `"guards": [ids]`;
the JEALOUSY fact is on the BOARD when any hero is close or lover with a guarded person, whatever the guard feels for
that hero (Captain Luca and Ilona, his betrothed; the lord and his two brides). `jealous_of` stays as it was."""

from dataclasses import replace

from game.dm.board_bonds import jealousy
from game.dm.board_text import board_text
from game.state import romance
from game.table.stagehand import Stagehand
from tests.table.mature_act import MAPLE, MARKET, MAYOR, mature_content
from tests.table.real_world import real_game


def guarded_stage(mayor: dict) -> Stagehand:
    content = mature_content()
    people = dict(content.act.people)
    people["mayor"] = replace(people["mayor"], romance=mayor)
    return Stagehand(real_game(MARKET), replace(content, act=replace(content.act, people=people)))


def lines(stage) -> list[str]:
    return [line for line in board_text(stage.game, stage.content).splitlines() if line.startswith("JEALOUSY")]


def test_a_guard_is_jealous_when_any_hero_grows_close_to_the_one_guarded():
    stage = guarded_stage({**MAYOR, "guards": ["maple"]})
    romance.set_bond(stage.game, "nina", "maple", "close")  # the mayor is a stranger to Nina
    assert lines(stage) == [
        "JEALOUSY: Mayor Hollyhock Butterbun (mayor) is jealous: Maple Crumbsworth is close to Nina, and Maple "
        "Crumbsworth is one Mayor Hollyhock Butterbun guards as their own."
    ]


def test_a_lover_counts_and_warm_does_not():
    stage = guarded_stage({**MAYOR, "guards": ["maple"]})
    romance.set_bond(stage.game, "roman", "maple", "warm")
    assert lines(stage) == []
    romance.set_bond(stage.game, "roman", "maple", "close")
    romance.set_bond(stage.game, "roman", "maple", "lover")
    assert lines(stage) == [
        "JEALOUSY: Mayor Hollyhock Butterbun (mayor) is jealous: Maple Crumbsworth is Roman's lover, and Maple "
        "Crumbsworth is one Mayor Hollyhock Butterbun guards as their own."
    ]


def test_a_guard_who_is_also_jealous_of_the_same_person_is_told_once():
    stage = guarded_stage({**MAYOR, "jealous_of": ["maple"], "guards": ["maple"]})
    romance.set_bond(stage.game, "roman", "mayor", "warm")
    romance.set_bond(stage.game, "roman", "maple", "close")
    found = lines(stage)
    assert len([line for line in found if line.startswith("JEALOUSY: Mayor")]) == 1
    assert "guards as their own" in found[0]


def test_without_guards_the_board_is_as_before():
    stage = guarded_stage(MAYOR)
    romance.set_bond(stage.game, "nina", "maple", "lover")
    assert lines(stage) == []
    plain = jealousy(stage.game, stage.content, list(stage.game.here()))
    assert plain == []
    assert MAPLE["jealous_of"] == ["mayor"]  # Maple's own jealousy is untouched by the field
