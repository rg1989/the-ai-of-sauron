"""The DM's brain as it was before the settings: GLM over Z.AI, with its key and model from the environment. The
providers (GLM, Claude, OpenAI, Gemini, Custom) live in game/dm/providers/; the one the host chose is
game/dm/chosen.py ChosenBrain. This module keeps the old names every caller and test imports.

Brain(key=None, model=None, ...).reply(system, user) -> the reply object; BrainError and Unparsable as before.
"""

import os

from game.dm.providers.base import (
    DEADLINE,
    FIRST_TRY,
    JSON_TAIL,
    MAX_TOKENS,
    TRANSIENT_CODES,
    BrainError,
    Declined,
    Unparsable,
    http_post,
    is_transient,
)
from game.dm.providers.glm import DEFAULT_MODEL, ZAI_URL, GlmAsker, read_json_text

__all__ = [
    "DEADLINE",
    "DEFAULT_MODEL",
    "FIRST_TRY",
    "JSON_TAIL",
    "MAX_TOKENS",
    "TRANSIENT_CODES",
    "ZAI_URL",
    "Brain",
    "BrainError",
    "Declined",
    "Unparsable",
    "http_post",
    "is_transient",
    "read_json_text",
]


class Brain(GlmAsker):
    """GLM with ZAI_API_KEY and DM_MODEL from the environment unless given."""

    def __init__(self, key: str | None = None, model: str | None = None, url: str = ZAI_URL, **more):
        key = os.environ.get("ZAI_API_KEY", "") if key is None else key
        super().__init__(key=key, model=model or os.environ.get("DM_MODEL") or DEFAULT_MODEL, **more)
        self._url = url

    def url(self) -> str:
        return self._url
