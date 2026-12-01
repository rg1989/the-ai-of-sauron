"""How the game start wires the Usage tab (game/__main__.py usage_view, game/config.py GEMINI_SPEND): the decider's
own count, why there are no decisions when the decider is off, the ElevenLabs key read from the settings at the
moment the tab asks, and the Gemini ledger's file from the environment."""

import os

from game.__main__ import usage_view
from game.config import Config
from game.decide.decider import Decider
from game.decide.usage import Usage
from game.usage.gemini_spend import GeminiSpend


class Store:
    def __init__(self):
        self.key = ""

    def eleven(self):
        return {"key": self.key, "model": "m", "typed": False}


def config(tmp_path, **env):
    return Config.from_env({"DECIDE_USAGE": str(tmp_path / "d.json"), **env}, root=str(tmp_path))


def test_the_gemini_ledger_file_comes_from_the_environment(tmp_path):
    assert config(tmp_path, GEMINI_SPEND=str(tmp_path / "g.json")).gemini_spend == str(tmp_path / "g.json")
    default = os.path.join(os.path.expanduser("~"), ".cache", "ai-dm", "gemini-spend.json")
    assert config(tmp_path).gemini_spend == default


def test_no_decider_says_why(tmp_path):
    spend = GeminiSpend(tmp_path / "g.json")
    off = usage_view(config(tmp_path, DECIDE="off"), Store(), None, spend).view()["decisions"]
    assert "DECIDE=off" in off["off"]
    keyless = usage_view(config(tmp_path), Store(), None, spend).view()["decisions"]
    assert "No Cloudflare keys" in keyless["off"]


def test_the_deciders_own_count_is_shown(tmp_path):
    decider = Decider("acc", "tok", Usage(tmp_path / "d.json"))
    decider.usage.add(12.5)
    row = usage_view(config(tmp_path), Store(), decider, GeminiSpend(tmp_path / "g.json")).view()["decisions"]
    assert row["used"] == 12.5


def test_the_eleven_key_is_the_one_the_settings_hold_when_the_tab_asks(tmp_path):
    store = Store()
    view = usage_view(config(tmp_path), store, None, GeminiSpend(tmp_path / "g.json"))
    assert view.view()["voice"] == {"off": "No ElevenLabs key is set."}
    seen = []
    view.voices.read = lambda key: seen.append(key) or {"used": 1, "limit": 2, "resets": None, "plan": "free"}
    store.key = "typed-later-key-0000"
    assert view.view()["voice"]["used"] == 1
    assert seen == ["typed-later-key-0000"]
