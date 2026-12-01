"""Life meets the heroes and its own kind (docs/decisions.md 2 and 2a): facing a hero beside it, foes that stay at
their post, and a hostile that sees a hero after a round (chats: test_life_chats.py)."""

import random

from game.decide.fake import FakeDecider
from game.rules import notice, sight
from game.rules.grid import distance, facing, parse_cell
from game.table.jobs import JOBS
from tests.table.life_tables import WELL_LANE_NORTH, choice, cues, life_table, quiet
from tests.table.real_world import real_content
from tests.table.tables import close

MAYOR = parse_cell("V17")
SHUFFLE = "a3"  # nib and gorp: their two written activities, look around (a2), shuffle (a3)


def test_a_hero_beside_a_figure_makes_it_stop_and_face_them(tmp_path):
    fake = FakeDecider()
    table, screens = life_table(tmp_path, fake, ({"roman": "W17", "nina": "Z16"}, "Z15"))
    try:
        with table.lock:
            assert table.life.face()
            assert not table.life.face()  # it faces them already: nothing more
        assert table.game.figures["mayor"].facing == facing(MAYOR, parse_cell("W17"))
        assert [b["who"] for b in quiet(screens, "face")] == ["mayor"]
        assert not table.life.round() and fake.calls == []  # she is not asked while a hero stands beside her
    finally:
        close(table)


def test_she_goes_on_once_no_hero_is_near(tmp_path):
    fake = FakeDecider()
    table, _ = life_table(tmp_path, fake, ({"roman": "W17", "nina": "Z16"}, "Z15"))
    try:
        with table.lock:
            table.life.face()
            table.game.figures["roman"].cell = parse_cell("Y16")
        assert table.life.round()
        assert list(fake.calls[0][2]) == ["mayor"]
    finally:
        close(table)


def test_foes_shuffle_but_stay_within_two_squares_of_their_post(tmp_path):
    rounds = 8
    fake = FakeDecider(*[{"nib": choice(SHUFFLE), "gorp": choice(SHUFFLE)}] * rounds)
    table, screens = life_table(tmp_path, fake, WELL_LANE_NORTH)
    people = real_content().act.people
    try:
        moved = set()
        for _ in range(rounds):
            table.life.round()
            for who in ("nib", "gorp"):
                cell = table.game.figures[who].cell
                assert distance(cell, people[who].cell) <= 2, (who, cell)
                assert who in sight.in_sight(table.game, table.content), (who, cell)  # a shuffle stays in view
                moved.add((who, cell))
            table.clock.advance(50)
        assert len(moved) > 2
        assert cues(screens, "walk")
    finally:
        close(table)


def test_a_hostile_that_sees_a_hero_after_a_round_notices_the_party(tmp_path):
    table, _ = life_table(tmp_path, FakeDecider(), ({"roman": "K19", "nina": "J17"}, "J18"), noticed=())
    queued = []
    table.run = lambda job, reason="dm", *args: queued.append((job, reason))
    try:
        assert notice.noticed(table.game, table.content) == ["pie-thieves"]
        table.life.round()
        assert queued == [("life_noticed", "dm")]
    finally:
        close(table)


def test_the_life_noticed_job_starts_the_fight_as_after_a_move(tmp_path):
    table, _ = life_table(tmp_path, FakeDecider(), ({"roman": "K19", "nina": "J17"}, "J18"), noticed=())
    try:
        assert "life_noticed" in JOBS
        table.run("life_noticed")
        assert table.idle(30)
        assert "pie-thieves" in table.game.noticed or table.game.fight is not None
    finally:
        close(table)


def test_the_grand_pie_keeps_still_and_folio_never_lives(tmp_path):
    fake = FakeDecider()
    table, _ = life_table(tmp_path, fake, ({"roman": "AB30", "nina": "AC30"}, "AA30"))
    try:
        with table.lock:
            plan = table.life.prepare()
        assert "grand-pie" in sight.in_sight(table.game, table.content)  # seen, and still not asked
        assert "maple" in plan.questions
        assert "grand-pie" not in plan.questions and "folio" not in plan.questions
    finally:
        close(table)


def test_a_figure_with_no_written_life_gets_the_idle_one(tmp_path):
    table, _ = life_table(tmp_path, FakeDecider(), ({"roman": "AK16", "nina": "AL16"}, "AK17"))
    table.rng = random.Random(1)
    try:
        with table.lock:
            plan = table.life.prepare()
        assert plan is not None and "sprocket" in plan.options
        kinds = [a.kind for a in plan.options["sprocket"]]
        assert kinds[:3] == ["turn", "shuffle", "emote"]
    finally:
        close(table)
