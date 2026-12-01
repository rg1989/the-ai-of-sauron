"""The decider's settings (docs/decisions.md section 1): the two Cloudflare keys, DECIDE=off, DECIDE_USAGE."""

import io
import os

from game.__main__ import build
from game.config import Config
from game.decide.decider import Decider

KEYS = {"CLOUDFLARE_ACCOUNT_ID": "acc", "CLOUDFLARE_API_TOKEN": "tok-secret"}


def test_the_keys_and_the_switch_come_from_the_environment(tmp_path):
    config = Config.from_env({**KEYS, "DECIDE": "off", "DECIDE_USAGE": str(tmp_path / "u.json")})
    assert (config.cloudflare_account, config.cloudflare_token) == ("acc", "tok-secret")
    assert config.decide == "off"
    assert config.decide_usage == str(tmp_path / "u.json")
    assert "tok-secret" not in repr(config)


def test_the_defaults_are_on_and_one_usage_file_for_the_mac(tmp_path):
    config = Config.from_env({}, root=str(tmp_path))
    assert (config.cloudflare_account, config.cloudflare_token, config.decide) == ("", "", "on")
    assert config.decide_usage == os.path.join(os.path.expanduser("~"), ".cache", "ai-dm", "decide-usage.json")


def env_for(tmp_path, **more) -> dict:
    base = {"DM_SAVES": str(tmp_path / "saves"), "VOICE": "off", "DM_PORT": "0", "ZAI_API_KEY": ""}
    return {**base, "DECIDE_USAGE": str(tmp_path / "usage.json"), **more}


def built_decider(tmp_path, env):
    table, server = build(Config.from_env(env), io.StringIO(), env=env)
    try:
        return table.decider
    finally:
        server.server_close()
        table.stop()
        table.speaker.close(5)


def test_build_gives_the_table_a_decider_with_both_keys(tmp_path):
    assert isinstance(built_decider(tmp_path, env_for(tmp_path, **KEYS)), Decider)
    assert not (tmp_path / "usage.json").exists()  # no call was made


def test_build_gives_no_decider_without_keys_or_when_off(tmp_path):
    assert built_decider(tmp_path, env_for(tmp_path)) is None
    assert built_decider(tmp_path, env_for(tmp_path, DECIDE="off", **KEYS)) is None
