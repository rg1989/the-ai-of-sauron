"""What the game spent on Gemini: Google gives an API key no balance, so the game counts the tokens of every Gemini
answer it is billed for (game/dm/providers/base.py tells the tally) and prices them from a dated table.

    GeminiSpend(path, clock=time.time)          clock: seconds since 1970 (tests move it)
    .count(provider, model, given, made, cached) the providers' tally: only "gemini" is counted
    .add(model, given, made, cached) -> usd     one answer: fresh input, cached input and output (thinking too)
    .today(), .month() -> {"usd", "calls"}      on today's UTC day, in this UTC month
    price_of(model, day) -> (input, output, cached) dollars a million tokens on that day

The file is {"days": {"YYYY-MM-DD": {"usd": x, "calls": n}}}, the last DAYS_KEPT days. It is read on every call, so
other runs on this Mac count too. A missing or broken file counts nothing; a disk that refuses is logged and the
count is kept in memory for this run.
"""

import json
import logging
import os
import threading
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

log = logging.getLogger("game.usage")

DAYS_KEPT = 62
MILLION = 1_000_000

# Standard paid tier, prompts under 200k tokens, from aistudio.google.com/docs/pricing read on 2026-11-18:
# model -> [(from this UTC day, input, output with thinking, cached input)], dollars a million tokens. The page
# says gemini-4-carbon and -argon double on 2026-12-01, gemini-3.8-flash and -3.6-flash on 2027-01-01.
PRICES = {
    "gemini-4-carbon": [("2026-11-18", 2.00, 10.00, 0.10), ("2026-12-01", 4.00, 20.00, 0.20)],
    "gemini-4-argon": [("2026-11-18", 2.00, 10.00, 0.10), ("2026-12-01", 4.00, 20.00, 0.20)],
    "gemini-4-hydrogen": [("2026-11-18", 1.50, 7.50, 0.075)],
    "gemini-3.8-flash": [("2026-11-18", 0.75, 3.75, 0.075), ("2027-01-01", 1.50, 7.50, 0.15)],
    "gemini-3.6-flash": [("2026-11-18", 0.75, 3.75, 0.075), ("2027-01-01", 1.50, 7.50, 0.15)],
    "gemini-3.5-flash-lite": [("2026-11-18", 0.30, 2.50, 0.03)],
    "gemini-3.1-flash-lite": [("2026-11-18", 0.25, 1.50, 0.025)],
    "gemini-3.1-pro-preview": [("2026-11-18", 2.00, 12.00, 0.20)],
    "gemini-3-flash-preview": [("2026-11-18", 0.50, 3.00, 0.05)],
    "gemini-2.5-flash-lite": [("2026-11-18", 0.10, 0.40, 0.01)],
}


def price_of(model: str, day: str) -> tuple[float, float, float]:
    """The price on that day; a model the table does not know costs the dearest rate (never under-counted)."""
    dated = PRICES.get(model)
    if not dated:
        return _dearest(day)
    held = [entry for entry in dated if entry[0] <= day] or dated[:1]
    return held[-1][1:]


def _dearest(day: str) -> tuple[float, float, float]:
    known = [price_of(model, day) for model in PRICES]
    return max(p[0] for p in known), max(p[1] for p in known), max(p[2] for p in known)


def cost(model: str, day: str, given: int, made: int, cached: int) -> float:
    rate_in, rate_out, rate_cached = price_of(model, day)
    cached = min(max(cached, 0), max(given, 0))
    fresh = max(given, 0) - cached
    return (fresh * rate_in + cached * rate_cached + max(made, 0) * rate_out) / MILLION


class GeminiSpend:
    def __init__(self, path, clock=time.time):
        self.path = Path(path)
        self.clock = clock
        self._lock = threading.Lock()
        self._mine: dict = {}  # the days as this run last counted them

    def count(self, provider: str, model: str, given: int, made: int, cached: int) -> None:
        if provider == "gemini":
            self.add(model, given, made, cached)

    def add(self, model: str, given: int, made: int, cached: int) -> float:
        with self._lock:
            day = self._day()
            usd = cost(model, day, given, made, cached)
            days = self._days()
            spent = days.get(day, {"usd": 0.0, "calls": 0})
            days[day] = {"usd": spent["usd"] + usd, "calls": spent["calls"] + 1}
            self._mine = _recent(days, day)
            self._write(self._mine)
            return usd

    def today(self) -> dict:
        with self._lock:
            return _sum(self._days(), self._day())

    def month(self) -> dict:
        with self._lock:
            return _sum(self._days(), self._day()[:7])

    def _day(self) -> str:
        return datetime.fromtimestamp(self.clock(), UTC).strftime("%Y-%m-%d")

    def _days(self) -> dict:
        """The file's days, with this run's own count where the file holds less (a disk that refused)."""
        days = _read(self.path)
        for day, spent in self._mine.items():
            if spent["calls"] > days.get(day, {"calls": 0})["calls"]:
                days[day] = dict(spent)
        return days

    def _write(self, days: dict) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            spare = self.path.with_name(f"{self.path.name}.{os.getpid()}.tmp")
            spare.write_text(json.dumps({"days": days}), encoding="utf-8")
            os.replace(spare, self.path)
        except OSError as err:
            log.error("Gemini spend could not be written to %s: %s", self.path, err)


def _sum(days: dict, prefix: str) -> dict:
    found = [spent for day, spent in days.items() if day.startswith(prefix)]
    return {"usd": sum(s["usd"] for s in found), "calls": sum(s["calls"] for s in found)}


def _recent(days: dict, today: str) -> dict:
    first = (datetime.strptime(today, "%Y-%m-%d") - timedelta(days=DAYS_KEPT)).strftime("%Y-%m-%d")
    return {day: spent for day, spent in sorted(days.items()) if day >= first}


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    days = data.get("days") if isinstance(data, dict) else None
    if not isinstance(days, dict):
        return {}
    return {day: spent for day, value in days.items() if (spent := _spent(value))}


def _spent(value) -> dict | None:
    """One day's entry, or None when it is not {"usd": number, "calls": number}."""
    if not isinstance(value, dict):
        return None
    usd, calls = value.get("usd"), value.get("calls")
    numbers = all(isinstance(n, int | float) and not isinstance(n, bool) for n in (usd, calls))
    return {"usd": float(usd), "calls": int(calls)} if numbers else None
