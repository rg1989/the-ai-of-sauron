"""The decider reaches the table and every job's stage (docs/decisions.md section 1, Wiring)."""

from game.decide.fake import FakeDecider
from game.table.director import Work
from game.table.table import Table
from game.voice.engines import SilentEngine
from game.voice.speaker import Speaker
from tests.table.real_world import real_content
from tests.table.tables import Clock, close


def test_the_table_keeps_its_decider_and_a_jobs_stage_and_its_forks_get_it(tmp_path):
    content = real_content()
    fake = FakeDecider()
    speaker = Speaker(SilentEngine(), content.voices, tmp_path)
    table = Table(content, None, speaker, tmp_path, clock=Clock(), ticker=False, decider=fake)
    try:
        assert table.decider is fake
        work = Work(table, table.generation)
        assert work.stage.decider is fake
        assert work.stage.fork().decider is fake
    finally:
        close(table)


def test_without_a_decider_the_table_has_none(tmp_path):
    content = real_content()
    speaker = Speaker(SilentEngine(), content.voices, tmp_path)
    table = Table(content, None, speaker, tmp_path, clock=Clock(), ticker=False)
    try:
        assert table.decider is None
        assert Work(table, table.generation).stage.decider is None
    finally:
        close(table)
