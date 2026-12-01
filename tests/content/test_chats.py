"""The `chats` of an act person (docs/decisions.md section 2a, docs/contracts.md 1.2): exchanges of 2 to 4 written
lines, each at most 60 characters, with a person of the act or "anyone", naming only what the DM's lint allows."""

import dataclasses
from pathlib import Path

import pytest

from game.content import check_chats
from game.content.load import build_person, load

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def content():
    return load(REPO / "content")


def with_chats(content, who: str, chats):
    person = dataclasses.replace(content.act.people[who], chats=tuple(chats))
    act = dataclasses.replace(content.act, people={**content.act.people, who: person})
    return dataclasses.replace(content, act=act)


def problems_of(content, who: str, *chats) -> list[str]:
    return check_chats.problems(with_chats(content, who, chats))


def test_the_real_chats_pass(content):
    assert check_chats.problems(content) == []


def test_the_chats_are_written_for_the_thieves_the_toll_gate_and_the_townsfolk(content):
    people = content.act.people
    assert any(c["with"] == "gorp" for c in people["nib"].chats)
    assert any(c["with"] == "nib" for c in people["gorp"].chats)
    for who in ("snikk", "fizzwick", "nubbin"):
        assert people[who].chats, who
    for who in ("professor", "mayor", "granny", "maple", "gilda"):
        assert any(c["with"] == "anyone" for c in people[who].chats), who


def test_the_loader_reads_chats_and_none_is_empty():
    base = {"id": "x", "name": "X", "kind": "person", "zone": "z", "cell": "A1", "side": "neutral"}
    assert build_person(base, {}, {}).chats == ()
    chats = [{"with": "anyone", "lines": ["Nice day.", "It is."]}]
    assert build_person({**base, "chats": chats}, {}, {}).chats == (
        {"with": "anyone", "lines": ["Nice day.", "It is."]},
    )


def test_a_line_over_sixty_characters_is_refused(content):
    long = "a" * 61
    found = problems_of(content, "nib", {"with": "gorp", "lines": ["Pies.", long]})
    assert found == ["person nib: chat 1: line 2 has 61 characters; at most 60"]


def test_a_name_the_lint_would_refuse_is_refused(content):
    found = problems_of(content, "nib", {"with": "gorp", "lines": ["Did you see Bartholomew?", "Pies."]})
    assert found == ["person nib: chat 1: line 1 names 'Bartholomew', who is nobody of the act or the board"]
    for line in ("Bartholomew says so.", "Bartholomew, the baker's boy, did.", "Hold the basket, Bartholomew."):
        found = problems_of(content, "nib", {"with": "gorp", "lines": [line, "Pies."]})
        assert found and "Bartholomew" in found[0], line
    assert problems_of(content, "nib", {"with": "gorp", "lines": ["Hold the basket.", "Eating? Assets!"]}) == []


def test_people_places_and_kinds_of_the_act_are_fine(content):
    lines = ["Gorp, the Mayor wants the Bloomfest pies.", "Thimblewick has a kobold problem, Nib."]
    assert problems_of(content, "nib", {"with": "gorp", "lines": lines}) == []


def test_the_shape_is_checked(content):
    assert problems_of(content, "nib", {"with": "gorp", "lines": ["Only one."]}) == [
        "person nib: chat 1: has 1 lines; give 2 to 4"
    ]
    assert problems_of(content, "nib", {"with": "nobody", "lines": ["Hi.", "Hi."]}) == [
        "person nib: chat 1: with 'nobody' is not a person of the act or \"anyone\""
    ]
    assert problems_of(content, "nib", {"with": "nib", "lines": ["Hi.", "Hi."]}) == [
        "person nib: chat 1: nib cannot chat with itself"
    ]
    assert problems_of(content, "nib", {"with": "gorp", "lines": ["Hi.", "  "]}) == [
        "person nib: chat 1: line 2 is empty"
    ]
    assert problems_of(content, "nib", {"with": "gorp", "lines": ["Hi.", "Hi."], "mood": "x"}) == [
        "person nib: chat 1: unknown key 'mood' (a chat has with, lines)"
    ]


def test_the_companion_and_a_still_figure_do_not_chat(content):
    found = problems_of(content, "folio", {"with": "anyone", "lines": ["Hi.", "Hi."]})
    assert found == ["person folio: the companion follows the party and does not chat"]
    found = problems_of(content, "grand-pie", {"with": "anyone", "lines": ["Delicious.", "Hi."]})
    assert found == ['person grand-pie: keeps still ("life": []) and does not chat']


def with_lines(content, who: str, **lines):
    person = dataclasses.replace(content.act.people[who], **{key: tuple(value) for key, value in lines.items()})
    act = dataclasses.replace(content.act, people={**content.act.people, who: person})
    return dataclasses.replace(content, act=act)


def test_everyone_who_chats_has_brushoffs_and_snubbed_lines(content):
    for person in content.act.people.values():
        if person.chats:
            assert person.brushoffs and person.snubbed, person.id


def test_the_loader_reads_brushoffs_and_snubbed():
    base = {"id": "x", "name": "X", "kind": "person", "zone": "z", "cell": "A1", "side": "neutral"}
    person = build_person({**base, "brushoffs": ["Not now."], "snubbed": ["Fine, then."]}, {}, {})
    assert person.brushoffs == ("Not now.",) and person.snubbed == ("Fine, then.",)
    assert build_person(base, {}, {}).brushoffs == ()


def test_brushoffs_and_snubbed_lines_are_checked_like_chats(content):
    found = check_chats.problems(with_lines(content, "gorp", brushoffs=["Not now, Bartholomew.", "b" * 61]))
    assert found == [
        "person gorp: brushoff 1 names 'Bartholomew', who is nobody of the act or the board",
        "person gorp: brushoff 2 has 61 characters; at most 60",
    ]
    found = check_chats.problems(with_lines(content, "nib", snubbed=["  "]))
    assert found == ["person nib: snubbed 1 is empty"]
