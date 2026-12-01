"""The list of DM brain providers (game/dm/providers/__init__.py): ids, names, defaults, and who is ready."""

import pytest

from game.dm import providers
from game.dm.brain import Brain
from game.dm.providers.claude import ClaudeAsker
from game.dm.providers.gemini import GeminiAsker
from game.dm.providers.glm import GlmAsker
from game.dm.providers.openai import CustomAsker, OpenAIAsker


def test_the_providers_in_the_order_the_settings_list_them():
    assert list(providers.PROVIDERS) == ["glm", "claude", "openai", "gemini", "custom"]
    names = [spec.name for spec in providers.PROVIDERS.values()]
    assert names == ["GLM (Z.AI)", "Claude (Anthropic)", "OpenAI", "Gemini", "Custom"]


def test_each_has_a_default_model_and_its_environment_key():
    specs = providers.PROVIDERS
    assert specs["glm"].model == "glm-5.3" and specs["glm"].env_key == "ZAI_API_KEY"
    assert specs["claude"].model == "claude-sonnet-5-5" and specs["claude"].env_key == "ANTHROPIC_API_KEY"
    assert {"claude-haiku-5-5", "claude-opus-5-5", "claude-fable-5-2"} <= set(specs["claude"].suggested)
    assert specs["openai"].env_key == "OPENAI_API_KEY"
    assert specs["gemini"].env_key == "GEMINI_API_KEY"
    assert specs["custom"].env_key == "" and specs["custom"].model == ""


@pytest.mark.parametrize(
    "pid, kind",
    [("glm", GlmAsker), ("claude", ClaudeAsker), ("openai", OpenAIAsker), ("gemini", GeminiAsker)],
)
def test_make_gives_that_provider_with_its_model_and_key(pid, kind):
    asker = providers.make(pid, key="test-key", model="m-1", address="")
    assert type(asker) is kind
    assert (asker.key, asker.model) == ("test-key", "m-1")


def test_make_custom_keeps_its_address():
    asker = providers.make("custom", key="", model="local", address="http://localhost:11434/v1")
    assert type(asker) is CustomAsker and asker.address == "http://localhost:11434/v1"


def test_an_empty_model_takes_the_default():
    assert providers.make("claude", key="k", model="", address="").model == "claude-sonnet-5-5"


def test_an_unknown_provider_is_an_error():
    with pytest.raises(ValueError, match="unknown brain provider"):
        providers.make("mystery", key="k", model="m", address="")


def test_ready_needs_a_key_and_custom_needs_an_address_instead():
    assert providers.ready("claude", key="k", model="", address="")
    assert not providers.ready("claude", key="", model="", address="")
    assert providers.ready("custom", key="", model="m", address="http://localhost:1234/v1")
    assert not providers.ready("custom", key="", model="m", address="")
    assert not providers.ready("custom", key="", model="m", address="ftp://nowhere")
    assert not providers.ready("custom", key="", model="", address="http://localhost:1234/v1")


def test_the_old_brain_is_the_glm_provider():
    assert issubclass(Brain, GlmAsker)
