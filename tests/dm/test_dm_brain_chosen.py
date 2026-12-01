"""ChosenBrain (game/dm/chosen.py): every reply goes to the provider the settings name now, so a change made while
the game runs holds from the DM's next answer (LESSONS R41)."""

import pytest

from game.dm.chosen import ChosenBrain
from game.dm.providers.base import BrainError
from game.settings import Settings


class Recording:
    """Stands in for a provider: answers with its own name."""

    def __init__(self, pid, key, model, address, made):
        self.pid, self.key, self.model, self.address = pid, key, model, address
        self.last = {"seconds": 1.0}  # as a real provider: seconds and tokens, no provider id
        made.append(self)

    def reply(self, system, user):
        if not self.key and self.pid != "custom":
            raise BrainError(f"no key for {self.pid}")
        return {"by": self.pid, "model": self.model}


@pytest.fixture
def made():
    return []


@pytest.fixture
def brain(tmp_path, made):
    env = {"ZAI_API_KEY": "test-zai", "GEMINI_API_KEY": "test-gemini"}
    store = Settings(tmp_path / "data", env=env)

    def make(pid, key, model, address):
        return Recording(pid, key, model, address, made)

    return ChosenBrain(store, make=make), store


def test_the_first_answer_comes_from_glm(brain):
    chosen, _ = brain
    assert chosen.reply("s", "u") == {"by": "glm", "model": "glm-5.3"}


def test_a_change_holds_from_the_next_answer(brain):
    chosen, store = brain
    chosen.reply("s", "u")
    store.change({"brain": {"chosen": "gemini"}})
    assert chosen.reply("s", "u")["by"] == "gemini"
    store.change({"brain": {"provider": {"id": "gemini", "model": "gemini-3.5-flash-lite"}}})
    assert chosen.reply("s", "u") == {"by": "gemini", "model": "gemini-3.5-flash-lite"}


def test_a_provider_is_made_again_only_when_its_settings_change(brain, made):
    chosen, store = brain
    chosen.reply("s", "u")
    chosen.reply("s", "u")
    assert len(made) == 1
    store.change({"brain": {"provider": {"id": "glm", "key": "test-typed"}}})
    chosen.reply("s", "u")
    assert len(made) == 2 and made[-1].key == "test-typed"


def test_last_tells_the_provider_that_answered(brain):
    chosen, _ = brain
    assert chosen.last == {}
    chosen.reply("s", "u")
    assert chosen.last == {"seconds": 1.0, "provider": "glm"}


def test_with_no_key_the_brain_fails_like_the_old_brain(tmp_path):
    store = Settings(tmp_path / "data", env={})
    with pytest.raises(BrainError, match="ZAI_API_KEY"):
        ChosenBrain(store).reply("s", "u")
