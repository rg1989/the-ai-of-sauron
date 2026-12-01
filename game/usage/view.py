"""The Usage view (docs/contracts.md GET /api/usage; SPEC 5b "Usage"): one row a paid or capped service, never a key.

    UsageView(decisions, voices, gemini, decisions_off="", clock=time.time)
        decisions: game/decide/usage.py Usage (the decider's count file, read even when this run's decider is off);
        voices: game/usage/voices.py VoiceBalance; gemini: game/usage/gemini_spend.py GeminiSpend;
        decisions_off: why this run makes no decisions ("" when the decider is on)
    .view() -> {"decisions": {"used", "cap", "free", "unit": "neurons", "resets"} | {"off"},
                "voice": {"used", "limit", "unit": "characters", "resets", "plan"} | {"off"},
                "gemini": {"today", "month", "unit": "USD", "counted": true, "calls", "link"}}
`resets` is an ISO time in UTC; the screen shows it in its own time. The route is the host's only (http.py).
"""

import time
from datetime import UTC, datetime, timedelta

from game.decide.decider import CAP

FREE = 10_000  # Cloudflare's free neurons a day (docs/decisions.md section 1)
GOOGLE_USAGE = "https://aistudio.google.com/usage"  # the real figure, with the host's Google sign-in


class UsageView:
    def __init__(self, decisions, voices, gemini, decisions_off: str = "", clock=time.time):
        self.decisions = decisions
        self.voices = voices
        self.gemini = gemini
        self.decisions_off = decisions_off
        self.clock = clock

    def view(self) -> dict:
        return {"decisions": self._decisions(), "voice": self.voices.view(), "gemini": self._gemini()}

    def _decisions(self) -> dict:
        if self.decisions_off:
            return {"off": self.decisions_off}
        used = round(self.decisions.today(), 1)
        return {"used": used, "cap": CAP, "free": FREE, "unit": "neurons", "resets": _next_midnight(self.clock())}

    def _gemini(self) -> dict:
        today, month = self.gemini.today(), self.gemini.month()
        return {
            "today": round(today["usd"], 4),
            "month": round(month["usd"], 4),
            "unit": "USD",
            "counted": True,
            "calls": month["calls"],
            "link": GOOGLE_USAGE,
        }


def _next_midnight(now: float) -> str:
    day = datetime.fromtimestamp(now, UTC).date() + timedelta(days=1)
    return f"{day.isoformat()}T00:00:00Z"
