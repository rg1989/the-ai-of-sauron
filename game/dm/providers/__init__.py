"""The DM's brain providers, one a file, with the shared HTTP and retry code in base.py. Each gives reply(system,
user) -> the same parsed reply object, and fails the same way (BrainError).

    PROVIDERS: id -> Spec(name, kind, env_key, model, suggested), in the order the settings list them
    make(id, key, model, address, **more) -> Asker      (more: deadline, post, pause, clock, tally)
    ready(id, key, model, address) -> bool              a key; for Custom an http(s) address and a model instead
"""

from typing import NamedTuple

from game.dm.providers import claude, gemini, glm, openai
from game.dm.providers.base import Asker


class Spec(NamedTuple):
    name: str
    kind: type
    env_key: str  # "" when the provider takes no key from the environment
    model: str  # the default model; "" when the host must type one
    suggested: tuple[str, ...]


PROVIDERS: dict[str, Spec] = {
    "glm": Spec("GLM (Z.AI)", glm.GlmAsker, "ZAI_API_KEY", glm.DEFAULT_MODEL, glm.SUGGESTED),
    "claude": Spec(
        "Claude (Anthropic)", claude.ClaudeAsker, "ANTHROPIC_API_KEY", claude.DEFAULT_MODEL, claude.SUGGESTED
    ),
    "openai": Spec("OpenAI", openai.OpenAIAsker, "OPENAI_API_KEY", openai.DEFAULT_MODEL, openai.SUGGESTED),
    "gemini": Spec("Gemini", gemini.GeminiAsker, "GEMINI_API_KEY", gemini.DEFAULT_MODEL, gemini.SUGGESTED),
    "custom": Spec("Custom", openai.CustomAsker, "", "", ()),
}


def spec_of(pid: str) -> Spec:
    if pid not in PROVIDERS:
        raise ValueError(f"unknown brain provider {pid!r} ({', '.join(PROVIDERS)})")
    return PROVIDERS[pid]


def make(pid: str, key: str, model: str, address: str, **more) -> Asker:
    """The provider `pid` asking with this key, model and address (an empty model takes the default)."""
    spec = spec_of(pid)
    return spec.kind(key=key, model=model or spec.model, address=address, **more)


def ready(pid: str, key: str, model: str, address: str) -> bool:
    return make(pid, key, model, address).missing() is None
