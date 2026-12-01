"""The narration lint against the real act (content/, another builder's): Roman and Nina in Thimblewick.
Skipped while the real content does not load. Review findings 4 and 9 and lines a DM writes there."""

import pytest

from game.content.model import Content
from game.dm.lint import lint
from game.dm.reply import Say
from game.state.model import Figure, Game, Held, Seat


@pytest.fixture(scope="module")
def content() -> Content:
    from pathlib import Path

    from game.content.load import load

    try:
        return load(Path("content"))
    except Exception as error:  # noqa: BLE001 - the content is another builder's, maybe half-written
        pytest.skip(f"the real content does not load yet: {error}")


def _held(slots: dict) -> dict[str, Held]:
    return {slot: Held(entry["item"]) for slot, entry in slots.items()}


def _person(p) -> Figure:
    return Figure(
        id=p.id, name=p.name, kind=p.kind, model=p.model, zone=p.zone, cell=p.cell, side=p.side, hp=5, max_hp=5,
        ac=10, speed=6, holds=_held(p.holds), wears=_held(p.wears), looks=p.looks, posted=p.posted, follows=p.follows,
    )  # fmt: skip


def _hero(content: Content, hero_id: str, cell, seat: int) -> Figure:
    sheet = content.heroes[hero_id]
    return Figure(
        id=hero_id, name=sheet["name"], kind="hero", model=hero_id, zone="thimblewick", cell=cell, side="hero",
        hp=8, max_hp=8, ac=12, speed=6, holds=_held(sheet.get("holds", {})), looks=sheet.get("looks", ""), seat=seat,
    )  # fmt: skip


@pytest.fixture
def game(content) -> Game:
    figures = {p.id: _person(p) for p in content.act.people.values()}
    figures["roman"] = _hero(content, "roman", (10, 21), 1)
    figures["nina"] = _hero(content, "nina", (11, 21), 2)
    figures["folio"].cell = (10, 22)  # the companion flies with the party
    seats = [Seat(1, "roman", "host", "Roman"), Seat(2, "nina", "c-1", "Nina")]
    return Game(
        id="g-real", world="dappled-downs", act=content.act.id, zone="thimblewick", phase="play",
        zones_open=["thimblewick"], seats=seats, figures=figures, ground=[], quests={},
    )  # fmt: skip


def narrate(text, game, content):
    return lint(Say("narrator", text), game, content)


def test_someone_named_only_in_the_acts_text_may_not_act_here(game, content):
    assert any("'Penny' is not on the BOARD" in p for p in narrate("Penny waves from the stall.", game, content))
    problems = narrate("Queen Buzzbelle buzzes over the hives.", game, content)
    assert any("Buzzbelle" in p and "not on the BOARD" in p for p in problems)


def test_bunting_is_a_word_of_the_zone_not_a_name(game, content):
    assert narrate("Bunting snaps over the Bloomfest Square.", game, content) == []


def test_plain_lines_of_the_well_lane_scene_pass(game, content):
    assert narrate("Nib clutches his pies and squeaks at Roman.", game, content) == []
    assert narrate("Roman whacks Nib with his staff.", game, content) == []
    assert narrate("Folio flutters at Roman's side.", game, content) == []


def test_the_sunglasses_are_still_refused(game, content):
    assert any("sunglasses" in p for p in narrate("Nib puts on a pair of sunglasses.", game, content))
