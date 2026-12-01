"""The `life` of an act person (docs/decisions.md sections 2 and 2a): 2 to 6 activities, or [] to keep still; each
`at` a place of the person's zone near their cell; each emote one the board plays."""

import dataclasses
from pathlib import Path

import pytest

from game.content import check_life
from game.content.load import build_person, load
from game.table.life_places import place_cell

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def content():
    return load(REPO / "content")


def with_life(content, who: str, life):
    person = dataclasses.replace(content.act.people[who], life=life)
    act = dataclasses.replace(content.act, people={**content.act.people, who: person})
    return dataclasses.replace(content, act=act)


def test_the_real_lives_pass(content):
    assert check_life.problems(content) == []


def test_the_townsfolk_have_lives_and_the_grand_pie_keeps_still(content):
    people = content.act.people
    for who in ("professor", "mayor", "granny", "maple", "gilda", "snikk", "fizzwick", "nubbin", "huffington"):
        assert 2 <= len(people[who].life) <= 6, who
    assert people["grand-pie"].life == ()
    assert people["folio"].life is None


def test_the_loader_keeps_no_key_apart_from_an_empty_list():
    base = {"id": "x", "name": "X", "kind": "person", "zone": "z", "cell": "A1", "side": "neutral"}
    assert build_person(base, {}, {}).life is None
    assert build_person({**base, "life": []}, {}, {}).life == ()
    assert build_person({**base, "life": [{"do": "sweep"}]}, {}, {}).life == ({"do": "sweep"},)


def test_a_place_is_a_cell_a_cell_name_or_a_named_place(content):
    zone = content.zones["thimblewick"]
    assert place_cell(zone, "X24") == (23, 23)
    assert place_cell(zone, [3, 4]) == (3, 4)
    assert place_cell(zone, "the oven") == place_cell(zone, "The oven")
    assert isinstance(place_cell(zone, "the moon"), str)


@pytest.mark.parametrize(
    ("life", "words"),
    [
        ([{"do": "sweep"}], "2 to 6"),
        ([{"do": "a"}, {"do": "b"}, {"do": "c"}, {"do": "d"}, {"do": "e"}, {"do": "f"}, {"do": "g"}], "2 to 6"),
        ([{"do": "sweep"}, {"do": ""}], "needs its do words"),
        ([{"do": "sweep"}, {"do": "fly", "at": "the moon"}], "the moon"),
        ([{"do": "sweep"}, {"do": "dance", "emote": "moonwalk"}], "moonwalk"),
        ([{"do": "sweep"}, {"do": "go far", "at": "A1"}], "farther than 10"),
        ([{"do": "sweep"}, {"do": "shout", "say": "hello"}], "say"),
    ],
)
def test_a_bad_life_is_refused(content, life, words):
    found = check_life.problems(with_life(content, "maple", tuple(life)))
    assert len(found) == 1 and words in found[0] and "maple" in found[0], found


def test_a_foes_place_is_within_two_squares_of_its_cell(content):
    nib = content.act.people["nib"]  # K23 on Well Lane
    near = with_life(content, "nib", ({"do": "sniff", "at": "L24"}, {"do": "grin"}))
    far = with_life(content, "nib", ({"do": "sniff", "at": "O23"}, {"do": "grin"}))
    assert nib.side == "foe"
    assert check_life.problems(near) == []
    assert "farther than 2" in check_life.problems(far)[0]


def test_the_companion_has_no_life(content):
    found = check_life.problems(with_life(content, "folio", ({"do": "a"}, {"do": "b"})))
    assert found and "folio" in found[0]
