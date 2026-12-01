"""The settings store (game/settings.py): data/settings.json under an injected data root. Defaults come from the
environment; a key typed in the settings wins over the environment's; the file is the owner's alone; an old or
broken file never stops the game."""

import json
import stat

import pytest

from game.settings import FILE, Settings, SettingsError

ENV = {"ZAI_API_KEY": "test-zai", "DM_MODEL": "glm-other", "ELEVENLABS_API_KEY": "test-eleven"}


@pytest.fixture
def store(tmp_path):
    return Settings(tmp_path / "data", env=ENV)


def test_the_defaults_come_from_the_environment(store):
    assert store.brain() == "glm"
    assert store.provider("glm") == {"model": "glm-other", "address": "", "key": "test-zai", "typed": False}
    assert store.provider("claude")["model"] == "claude-sonnet-5-5"
    assert store.voice() == "kokoro"
    assert store.eleven() == {"key": "test-eleven", "model": "eleven_v4_turbo", "typed": False}


def test_nothing_is_written_until_something_changes(store, tmp_path):
    store.brain()
    assert not (tmp_path / "data").exists()


def test_voice_comes_from_voice_and_brain_from_dm_brain(tmp_path):
    env = {"VOICE": "off", "DM_BRAIN": "gemini", "GEMINI_API_KEY": "test-gemini"}
    store = Settings(tmp_path / "data", env=env)
    assert (store.voice(), store.brain()) == ("off", "gemini")


def test_a_typed_key_wins_over_the_environments(store):
    store.change({"brain": {"provider": {"id": "glm", "key": "test-typed"}}})
    assert store.provider("glm")["key"] == "test-typed"
    assert store.provider("glm")["typed"] is True
    store.change({"brain": {"provider": {"id": "glm", "key": ""}}})  # an empty key: back to the environment's
    assert store.provider("glm") == {"model": "glm-other", "address": "", "key": "test-zai", "typed": False}


def test_a_change_is_kept_in_the_file_and_read_again(store, tmp_path):
    store.change({"brain": {"provider": {"id": "claude", "key": "test-claude", "model": "claude-haiku-5-5"}}})
    store.change({"brain": {"chosen": "claude"}, "voice": {"chosen": "elevenlabs", "model": "eleven_v4"}})
    again = Settings(tmp_path / "data", env=ENV)
    assert again.brain() == "claude"
    assert again.provider("claude") == {"model": "claude-haiku-5-5", "address": "", "key": "test-claude", "typed": True}
    assert again.voice() == "elevenlabs" and again.eleven()["model"] == "eleven_v4"


def test_the_file_is_readable_by_its_owner_only(store, tmp_path):
    store.change({"voice": {"key": "test-eleven-typed"}})
    path = tmp_path / "data" / FILE
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert json.loads(path.read_text())["voice"]["key"] == "test-eleven-typed"


def test_a_file_written_before_keeps_its_owner_only_permission(store, tmp_path):
    path = tmp_path / "data" / FILE
    path.parent.mkdir(parents=True)
    path.write_text("{}")
    path.chmod(0o644)
    store.change({"voice": {"chosen": "off"}})
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_a_broken_file_is_set_aside_and_the_defaults_hold(tmp_path):
    path = tmp_path / "data" / FILE
    path.parent.mkdir(parents=True)
    path.write_text("{not json")
    store = Settings(tmp_path / "data", env=ENV)
    assert store.brain() == "glm" and store.voice() == "kokoro"
    assert (tmp_path / "data" / "settings.json.broken").read_text() == "{not json"


def test_an_old_file_with_unknown_or_wrong_fields_keeps_what_it_can(tmp_path):
    path = tmp_path / "data" / FILE
    path.parent.mkdir(parents=True)
    old = {
        "brain": {"chosen": "palm", "providers": {"glm": {"model": 7, "key": "test-old"}, "palm": {"key": "x"}}},
        "voice": "kokoro",
        "theme": "dark",
    }
    path.write_text(json.dumps(old))
    store = Settings(tmp_path / "data", env=ENV)
    assert store.brain() == "glm"  # an unknown provider is not chosen
    assert store.provider("glm") == {"model": "glm-other", "address": "", "key": "test-old", "typed": True}
    assert store.voice() == "kokoro"


def test_a_chosen_provider_without_a_key_is_refused_and_nothing_changes(store):
    with pytest.raises(SettingsError, match="Claude \\(Anthropic\\) is not set up"):
        store.change({"brain": {"provider": {"id": "glm", "model": "glm-new"}, "chosen": "claude"}})
    assert store.brain() == "glm" and store.provider("glm")["model"] == "glm-other"


def test_a_key_and_a_choice_in_one_change(store):
    store.change({"brain": {"provider": {"id": "openai", "key": "test-openai"}, "chosen": "openai"}})
    assert store.brain() == "openai"


def test_custom_is_ready_with_an_address_and_a_model_and_no_key(store):
    with pytest.raises(SettingsError, match="Custom is not set up"):
        store.change({"brain": {"chosen": "custom"}})
    store.change({"brain": {"provider": {"id": "custom", "address": "http://localhost:11434/v1", "model": "llama"}}})
    store.change({"brain": {"chosen": "custom"}})
    assert store.provider("custom") == {
        "model": "llama",
        "address": "http://localhost:11434/v1",
        "key": "",
        "typed": False,
    }


def test_elevenlabs_needs_a_key_and_kokoro_its_files(tmp_path):
    store = Settings(tmp_path / "data", env={}, kokoro_ready=lambda: False)
    with pytest.raises(SettingsError, match="ElevenLabs is not set up"):
        store.change({"voice": {"chosen": "elevenlabs"}})
    with pytest.raises(SettingsError, match="Kokoro is not set up"):
        store.change({"voice": {"chosen": "kokoro"}})
    store.change({"voice": {"key": "test-eleven", "chosen": "elevenlabs"}})
    assert store.voice() == "elevenlabs"


@pytest.mark.parametrize(
    "change, why",
    [
        ("brain", "must be an object"),
        ({"music": {}}, "Unknown setting"),
        ({"brain": {"chosen": "palm"}}, "No brain provider"),
        ({"brain": {"provider": {"id": "palm"}}}, "No brain provider"),
        ({"brain": {"provider": {"id": "glm", "model": 3}}}, "model must be text"),
        ({"brain": {"provider": {"id": "glm", "model": "x" * 201}}}, "too long"),
        ({"brain": {"provider": {"id": "custom", "address": "ftp://x"}}}, "http"),
        ({"brain": {"provider": {"id": "glm", "address": "http://x"}}}, "Only Custom"),
        ({"brain": {"provider": {"id": "custom", "address": "http://me:test-secret@host/v1"}}}, "user name"),
        ({"brain": {"provider": {"id": "custom", "address": "http://me:1234@host/v1"}}}, "user name"),
        ({"brain": {"provider": {"id": "custom", "address": "https://@host/v1"}}}, "user name"),
        ({"brain": {"provider": {"id": "glm", "key": "bad key\n"}}}, "key"),
        ({"brain": {"flavour": "x"}}, "Unknown setting"),
        ({"voice": {"chosen": "piper"}}, "No voice engine"),
        ({"voice": {"pitch": 2}}, "Unknown setting"),
    ],
)
def test_a_bad_change_says_why(store, change, why):
    with pytest.raises(SettingsError, match=why):
        store.change(change)


def test_voice_off_and_dm_brain_in_the_environment_hold_for_that_run_over_the_file(tmp_path):
    """A playthrough (tools/playthrough/server.sh: VOICE=off) never spends on the host's paid engine or brain."""
    env = {**ENV, "GEMINI_API_KEY": "test-gemini"}
    Settings(tmp_path / "data", env=env).change({"brain": {"chosen": "gemini"}, "voice": {"chosen": "elevenlabs"}})
    run = Settings(tmp_path / "data", env={**env, "VOICE": "off", "DM_BRAIN": "glm"})
    assert (run.voice(), run.brain()) == ("off", "glm")
    played = Settings(tmp_path / "data", env={**env, "VOICE": "kokoro"})  # make play: kokoro is only a default
    assert (played.voice(), played.brain()) == ("elevenlabs", "gemini")
    run.change({"voice": {"chosen": "kokoro"}})  # the host may still change it in that run
    assert run.voice() == "kokoro"


def test_a_refused_address_with_a_password_is_never_kept_or_told_back(store):
    with pytest.raises(SettingsError) as refused:
        store.change({"brain": {"provider": {"id": "custom", "address": "http://me:test-secret@host/v1"}}})
    assert "test-secret" not in str(refused.value)
    assert store.provider("custom")["address"] == ""
