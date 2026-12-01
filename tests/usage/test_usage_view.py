"""The Usage view (game/usage/view.py UsageView, docs/contracts.md GET /api/usage): the decisions row from the
game's own count file, the voices row, and Gemini's spend counted by the game with Google's usage page."""

import json
from datetime import UTC, datetime

from game.decide.decider import CAP
from game.decide.usage import Usage
from game.usage.gemini_spend import GeminiSpend
from game.usage.view import FREE, GOOGLE_USAGE, UsageView

NOW = datetime(2026, 11, 18, 15, 0, tzinfo=UTC).timestamp()


class Voices:
    def view(self):
        return {"off": "No ElevenLabs key is set."}


def made(tmp_path, decisions_off=""):
    usage_file = tmp_path / "decide-usage.json"
    usage_file.write_text(json.dumps({"day": "2026-11-18", "neurons": 1234.5}))
    spend = GeminiSpend(tmp_path / "gemini-spend.json", clock=lambda: NOW)
    view = UsageView(
        Usage(usage_file, clock=lambda: NOW), Voices(), spend, decisions_off=decisions_off, clock=lambda: NOW
    )
    return view, spend


def test_the_decisions_row_is_todays_count_of_the_cap_and_the_next_utc_midnight(tmp_path):
    view, _ = made(tmp_path)
    row = view.view()["decisions"]
    assert row == {"used": 1234.5, "cap": CAP, "free": FREE, "unit": "neurons", "resets": "2026-11-19T00:00:00Z"}
    assert (CAP, FREE) == (9000, 10_000)


def test_yesterdays_count_reads_as_nothing_used_today(tmp_path):
    view, _ = made(tmp_path)
    (tmp_path / "decide-usage.json").write_text(json.dumps({"day": "2026-11-17", "neurons": 8000}))
    assert view.view()["decisions"]["used"] == 0


def test_a_decider_that_is_off_says_why(tmp_path):
    view, _ = made(tmp_path, decisions_off="No Cloudflare keys are set.")
    assert view.view()["decisions"] == {"off": "No Cloudflare keys are set."}


def test_the_voices_row_is_the_balance_objects(tmp_path):
    view, _ = made(tmp_path)
    assert view.view()["voice"] == {"off": "No ElevenLabs key is set."}


def test_the_gemini_row_is_what_the_game_counted_with_googles_page(tmp_path):
    view, spend = made(tmp_path)
    assert view.view()["gemini"] == {
        "today": 0.0,
        "month": 0.0,
        "unit": "USD",
        "counted": True,
        "calls": 0,
        "link": GOOGLE_USAGE,
    }
    spend.add("gemini-3.5-flash-lite", 1_000_000, 0, 0)
    row = view.view()["gemini"]
    assert (row["today"], row["month"], row["calls"]) == (0.3, 0.3, 1)
    assert GOOGLE_USAGE.startswith("https://aistudio.google.com/")
