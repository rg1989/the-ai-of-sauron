"""Settings come from the environment; every path hangs off an injectable root; nothing is created."""

import os

import pytest

from game.config import Config


def test_defaults_under_an_injected_root(tmp_path):
    config = Config.from_env({}, root=str(tmp_path))
    assert config.root == str(tmp_path)
    for name in ("content", "art", "music", "data", "saves", "web"):
        assert getattr(config, name) == os.path.join(str(tmp_path), name)
    assert (config.port, config.host, config.public_url, config.gate_key) == (8800, "127.0.0.1", "", "")
    assert (config.zai_key, config.model, config.voice, config.groq_key) == ("", "glm-5.3", "kokoro", "")


def test_nothing_is_created(tmp_path):
    Config.from_env({}, root=str(tmp_path / "nowhere"))
    assert not (tmp_path / "nowhere").exists()


def test_the_environment_sets_each_value(tmp_path):
    env = {
        "DM_PORT": "9001",
        "DM_HOST": "0.0.0.0",
        "DM_PUBLIC_URL": "https://dnd.example",
        "DM_GATE_KEY": "k3y",
        "ZAI_API_KEY": "zai",
        "DM_MODEL": "glm-x",
        "VOICE": "off",
        "GROQ_API_KEY": "groq",
    }
    config = Config.from_env(env, root=str(tmp_path))
    assert config.port == 9001 and config.host == "0.0.0.0"
    assert config.public_url == "https://dnd.example" and config.gate_key == "k3y"
    assert (config.zai_key, config.model, config.voice, config.groq_key) == ("zai", "glm-x", "off", "groq")


def test_dm_root_sets_the_root(tmp_path):
    config = Config.from_env({"DM_ROOT": str(tmp_path)})
    assert config.web == os.path.join(str(tmp_path), "web")


def test_the_default_root_is_the_repository():
    config = Config.from_env({})
    assert os.path.isfile(os.path.join(config.root, "pyproject.toml"))


def test_an_unknown_voice_or_a_bad_port_stops_the_start(tmp_path):
    with pytest.raises(ValueError, match="VOICE"):
        Config.from_env({"VOICE": "elevenlabs"}, root=str(tmp_path))
    with pytest.raises(ValueError, match="DM_PORT"):
        Config.from_env({"DM_PORT": "eighty"}, root=str(tmp_path))


def test_a_config_is_frozen(tmp_path):
    config = Config.from_env({}, root=str(tmp_path))
    with pytest.raises(AttributeError):
        config.port = 1
