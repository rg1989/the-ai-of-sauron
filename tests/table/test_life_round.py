"""A life round (docs/decisions.md sections 2 and 2a): who is asked, how a pick is staged, when nothing happens."""

from types import SimpleNamespace

import pytest

from game.decide.fake import FakeDecider
from game.rules.grid import distance, parse_cell
from game.table import life
from tests.table.life_tables import NOWHERE, cells, choice, cues, life_table, quiet
from tests.table.tables import close

STAGE = parse_cell("V16")  # the Bloomfest stage, the Mayor's first activity


@pytest.fixture
def square(tmp_path):
    fake = FakeDecider(*[{"mayor": choice("a0")}] * 5)
    table, screens = life_table(tmp_path, fake)
    yield table, screens, fake
    close(table)


def test_only_the_figures_the_party_sees_are_asked_with_clef_flash(square):
    table, _, fake = square
    assert table.life.round()
    model, state, questions = fake.calls[0]
    assert model == "clef-flash"
    assert list(questions) == ["mayor"]  # not Maple, Nib or Gorp (out of sight), not Folio, not a hero
    asked = questions["mayor"]
    assert asked["instructions"] == "What does Mayor Hollyhock Butterbun do next? Stay in character."
    words = list(asked["criteria"].values())
    assert words[0] == "rehearse her festival speech on the Bloomfest stage"
    assert words[-3:] == ["look around", "shuffle a step or two", "pause and think"]
    assert "Mayor Hollyhock Butterbun" in state and "Thimblewick" in state


def test_a_pick_is_a_silent_walk_and_its_emote_and_the_floor_is_never_touched(square):
    table, screens, _ = square
    floor = table.floor.view()
    table.life.round()
    walk, emote = cues(screens)
    assert walk["cue"] == "walk" and walk["who"] == "mayor" and walk["ambient"] is True
    assert emote == {**emote, "cue": "emote", "who": "mayor", "emote": "bow", "ambient": True}
    assert distance(table.game.figures["mayor"].cell, STAGE) <= 3
    assert table.floor.view() == floor and table.floor.wait is None
    screens.drain()
    assert not [b for b in screens.beats["host"] if b.get("kind") == "line"]  # silent


def test_a_failed_ask_is_a_uniform_pick(tmp_path):
    table, screens = life_table(tmp_path, FakeDecider())
    try:
        assert table.life.round()
        assert cues(screens) or quiet(screens, "face")
        assert table.life.until["mayor"] > table.clock()
    finally:
        close(table)


def test_nobody_in_sight_means_no_call_and_nobody_moves(tmp_path):
    fake = FakeDecider()
    table, screens = life_table(tmp_path, fake, NOWHERE)
    try:
        before = cells(table)
        assert not table.life.round()
        assert fake.calls == []
        assert cells(table) == before
        assert cues(screens) == []
    finally:
        close(table)


def test_no_round_without_a_screen_online_or_without_a_decider(tmp_path):
    fake = FakeDecider()
    table, _ = life_table(tmp_path, fake, online=False)
    try:
        assert not table.life.round() and fake.calls == []
        table.decider = None
        assert not table.life.round()
    finally:
        close(table)


def test_no_round_while_the_table_is_paused(square):
    table, screens, fake = square
    table.pausers.add("host")  # the game menu is open (docs/SPEC.md 5b, Pause)
    assert not table.life.round()
    assert fake.calls == [] and cues(screens) == []
    table.pausers.remove("host")
    assert table.life.round()


def test_an_activity_lasts_before_its_figure_is_asked_again(square):
    table, _, fake = square
    table.life.round()
    table.clock.advance(15)
    assert not table.life.round()
    assert len(fake.calls) == 1
    table.clock.advance(31)
    table.life.round()
    assert len(fake.calls) == 2


def _fight(table):
    table.game.fight = SimpleNamespace(current="nib", round=1, order=["nib"])


@pytest.mark.parametrize(
    "change",
    [
        lambda t: t.floor.busy("dm"),
        lambda t: setattr(t.game, "cutscene", "great-sneeze"),
        _fight,
        lambda t: setattr(t.director, "busy", lambda: True),
        lambda t: setattr(t, "generation", t.generation + 1),
    ],
    ids=["floor", "cutscene", "fight", "job", "new-game"],
)
def test_nothing_is_published_when_the_moment_passed_between_ask_and_apply(square, change):
    table, screens, _ = square
    with table.lock:
        plan = table.life.prepare()
    answers = table.life.ask(plan)
    before, seq = cells(table), table.beats.last_seq()
    change(table)
    assert not table.life.apply(plan, answers)
    assert table.beats.last_seq() == seq
    assert cells(table) == before


def test_the_ticker_starts_a_round_at_most_every_gap_seconds(square):
    table, _, fake = square
    table.life.spawn = lambda fn: fn()  # the round runs at once, no thread
    table.tick()
    table.clock.advance(1)
    table.tick()
    assert len(fake.calls) == 1
    table.clock.advance(life.GAP + max(life.LASTS))
    table.tick()
    assert len(fake.calls) == 2


def test_a_written_activity_out_of_the_party_sight_is_not_offered(tmp_path):
    # seen live: from R16 the Mayor walked to the notice board (AD13, 12 squares off, in the dark) and, out of
    # sight, never came back; so only the activities whose place the party sees are offered
    fake = FakeDecider()
    table, _ = life_table(tmp_path, fake, ({"roman": "R16", "nina": "R17"}, "P15"))
    try:
        assert table.life.round()
        words = list(fake.calls[0][2]["mayor"]["criteria"].values())
        assert "rehearse her festival speech on the Bloomfest stage" in words
        assert "check the Missing Pages board" not in words
    finally:
        close(table)


def test_what_a_figure_just_did_is_not_offered_again_at_once(square):
    # seen live: Clef gave the Professor "sneeze into a hankie" three rounds running; the next round offers the rest
    table, _, fake = square
    table.life.round()
    first = fake.calls[0][2]["mayor"]["criteria"]["a0"]
    table.clock.advance(46)
    table.life.round()
    again = list(fake.calls[1][2]["mayor"]["criteria"].values())
    assert first == "rehearse her festival speech on the Bloomfest stage"
    assert first not in again and "admire the statue of Thimble the First" in again


def test_a_hero_who_came_near_between_pick_and_stage_stops_that_figure(square):
    # review: a click walk is a command, so calm() still holds; the figure must not walk off beside the hero
    table, screens, _ = square
    with table.lock:
        plan = table.life.prepare()
    answers = table.life.ask(plan)
    rolled = table.life.pick(plan, answers)
    assert rolled is not None and rolled.picks
    who = rolled.picks[0].who
    hero = table.game.figures["roman"]
    with table.lock:
        mayor = table.game.figures[who]
        hero.cell = next(c for c in _around(mayor.cell) if _free(table.game, c))
    before = cells(table)[who]
    table.life.stage(plan, rolled, None)
    assert cells(table)[who] == before


def _around(cell):
    x, y = cell
    return [(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0)]


def _free(game, cell):
    return all(f.cell != cell for f in game.figures.values())
