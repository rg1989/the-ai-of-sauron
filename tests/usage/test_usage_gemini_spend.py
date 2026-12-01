"""The Gemini spend ledger (game/usage/gemini_spend.py): each Gemini answer's tokens times a dated price, kept by
UTC day in one small file; today and this month read back. Tests use a tmp_path file and a fixed clock."""

import json
from datetime import UTC, datetime

import pytest

from game.usage.gemini_spend import GeminiSpend, price_of

NOV_18 = datetime(2026, 11, 18, 15, 0, tzinfo=UTC).timestamp()
NOV_19 = datetime(2026, 11, 19, 0, 30, tzinfo=UTC).timestamp()
DEC_02 = datetime(2026, 12, 2, 9, 0, tzinfo=UTC).timestamp()
JAN_02 = datetime(2027, 1, 2, 9, 0, tzinfo=UTC).timestamp()


class Clock:
    def __init__(self, now):
        self.now = now

    def __call__(self):
        return self.now


def ledger(tmp_path, now=NOV_18):
    clock = Clock(now)
    return GeminiSpend(tmp_path / "gemini-spend.json", clock=clock), clock


def test_a_call_costs_its_fresh_input_cached_input_and_output_at_the_models_price(tmp_path):
    spend, _ = ledger(tmp_path)
    # gemini-3.8-flash in 2026: $0.75 in, $3.75 out, $0.075 cached, a million tokens
    usd = spend.add("gemini-3.8-flash", given=1_000_000, made=100_000, cached=400_000)
    assert usd == pytest.approx(0.6 * 0.75 + 0.4 * 0.075 + 0.1 * 3.75)
    assert spend.today() == {"usd": pytest.approx(usd), "calls": 1}


def test_the_price_follows_the_day_of_the_call(tmp_path):
    assert price_of("gemini-3.8-flash", "2026-12-31") == (0.75, 3.75, 0.075)
    assert price_of("gemini-3.8-flash", "2027-01-01") == (1.50, 7.50, 0.15)
    assert price_of("gemini-4-carbon", "2026-11-30") == (2.00, 10.00, 0.10)
    assert price_of("gemini-4-carbon", "2026-12-01") == (4.00, 20.00, 0.20)


def test_a_model_the_table_does_not_know_is_priced_at_the_dearest_rate(tmp_path):
    dearest = price_of("gemini-9-unknown", "2026-11-18")
    known = [price_of(m, "2026-11-18") for m in ("gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-4-hydrogen")]
    assert all(dearest[0] >= k[0] and dearest[1] >= k[1] for k in known)


def test_days_and_months_are_counted_apart(tmp_path):
    spend, clock = ledger(tmp_path)
    spend.add("gemini-3.5-flash-lite", 1_000_000, 0, 0)  # $0.30 on 18 Nov
    clock.now = NOV_19
    spend.add("gemini-3.5-flash-lite", 1_000_000, 0, 0)  # $0.30 on 19 Nov
    assert spend.today() == {"usd": pytest.approx(0.30), "calls": 1}
    assert spend.month() == {"usd": pytest.approx(0.60), "calls": 2}
    clock.now = DEC_02
    assert spend.today() == {"usd": 0.0, "calls": 0}
    assert spend.month() == {"usd": 0.0, "calls": 0}


def test_the_count_is_on_file_for_the_next_run(tmp_path):
    spend, _ = ledger(tmp_path)
    spend.add("gemini-3.8-flash", 2000, 100, 0)
    again, _ = ledger(tmp_path)
    assert again.today()["calls"] == 1
    kept = json.loads((tmp_path / "gemini-spend.json").read_text())
    assert list(kept["days"]) == ["2026-11-18"]


def test_old_days_fall_off_the_file(tmp_path):
    spend, clock = ledger(tmp_path)
    spend.add("gemini-3.8-flash", 2000, 100, 0)
    clock.now = JAN_02 + 90 * 86400
    spend.add("gemini-3.8-flash", 2000, 100, 0)
    kept = json.loads((tmp_path / "gemini-spend.json").read_text())
    assert "2026-11-18" not in kept["days"]


@pytest.mark.parametrize("text", ["", "not json", "[1, 2]", '{"days": 7}', '{"days": {"2026-11-18": "x"}}'])
def test_a_missing_or_broken_file_counts_nothing_and_is_written_anew(tmp_path, text):
    path = tmp_path / "gemini-spend.json"
    if text:
        path.write_text(text)
    spend = GeminiSpend(path, clock=Clock(NOV_18))
    assert spend.today() == {"usd": 0.0, "calls": 0}
    assert spend.month() == {"usd": 0.0, "calls": 0}
    spend.add("gemini-3.8-flash", 1000, 0, 0)
    assert spend.today()["calls"] == 1


def test_a_disk_that_refuses_keeps_the_count_for_this_run(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("x")
    spend = GeminiSpend(blocker / "gemini-spend.json", clock=Clock(NOV_18))
    spend.add("gemini-3.8-flash", 1000, 0, 0)
    assert spend.today()["calls"] == 1


def test_the_tally_counts_only_gemini(tmp_path):
    spend, _ = ledger(tmp_path)
    spend.count("glm", "glm-5.3-flash", 1000, 10, 0)
    spend.count("claude", "claude-x", 1000, 10, 0)
    assert spend.today()["calls"] == 0
    spend.count("gemini", "gemini-3.8-flash", 1000, 10, 0)
    assert spend.today()["calls"] == 1
