"""Settings from the environment (docs/SPEC.md section 10). Every path hangs off one root that tests inject.

Nothing here creates a folder or reads a file: the caller decides when the disk is touched.
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOICES = ("kokoro", "off")
DECIDE_USAGE = os.path.join("~", ".cache", "ai-dm", "decide-usage.json")  # one count for the whole Mac
GEMINI_SPEND = os.path.join("~", ".cache", "ai-dm", "gemini-spend.json")  # what the game spent on Gemini, by day


@dataclass(frozen=True)
class Config:
    root: str
    content: str
    art: str
    music: str
    data: str
    saves: str
    web: str
    port: int = 8800
    host: str = "127.0.0.1"
    public_url: str = ""  # the hub address shown as the invite link
    gate_key: str = ""  # set behind the hub: the secret the gate sends in X-Gate-Key
    zai_key: str = ""
    model: str = "glm-5.3"
    voice: str = "kokoro"  # kokoro | off
    voice_clips: bool = True  # a long line voiced as sentence clips; VOICE_CLIPS=off: one file a line (to measure)
    groq_key: str = ""
    cloudflare_account: str = field(default="", repr=False)  # the decider (docs/decisions.md section 1)
    cloudflare_token: str = field(default="", repr=False)
    decide: str = "on"  # DECIDE=off: no decider, every choice falls back to code
    decide_usage: str = ""  # the neurons spent today: DECIDE_USAGE, else ~/.cache/ai-dm/decide-usage.json
    gemini_spend: str = ""  # Gemini's tokens priced by day: GEMINI_SPEND, else ~/.cache/ai-dm/gemini-spend.json

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None, root: str | None = None) -> "Config":
        """The settings of this run. `env` defaults to os.environ; `root` to DM_ROOT, else this repository.
        DM_SAVES puts the saves elsewhere (a playthrough's own folder under recordings/)."""
        env = os.environ if env is None else env
        base = root or env.get("DM_ROOT") or REPO
        return cls(
            root=base,
            content=os.path.join(base, "content"),
            art=os.path.join(base, "art"),
            music=os.path.join(base, "music"),
            data=os.path.join(base, "data"),
            saves=env.get("DM_SAVES") or os.path.join(base, "saves"),
            web=os.path.join(base, "web"),
            port=_port(env.get("DM_PORT", "8800")),
            host=env.get("DM_HOST") or "127.0.0.1",
            public_url=env.get("DM_PUBLIC_URL", ""),
            gate_key=env.get("DM_GATE_KEY", ""),
            zai_key=env.get("ZAI_API_KEY", ""),
            model=env.get("DM_MODEL") or "glm-5.3",
            voice=_voice(env.get("VOICE") or "kokoro"),
            voice_clips=env.get("VOICE_CLIPS", "on") != "off",
            groq_key=env.get("GROQ_API_KEY", ""),
            cloudflare_account=env.get("CLOUDFLARE_ACCOUNT_ID", ""),
            cloudflare_token=env.get("CLOUDFLARE_API_TOKEN", ""),
            decide="off" if env.get("DECIDE", "on") == "off" else "on",
            decide_usage=env.get("DECIDE_USAGE") or os.path.expanduser(DECIDE_USAGE),
            gemini_spend=env.get("GEMINI_SPEND") or os.path.expanduser(GEMINI_SPEND),
        )


def _port(text: str) -> int:
    try:
        return int(text)
    except ValueError:
        raise ValueError(f"DM_PORT must be a number, not {text!r}.") from None


def _voice(name: str) -> str:
    if name not in VOICES:
        raise ValueError(f"VOICE must be one of {', '.join(VOICES)}, not {name!r}.")
    return name
