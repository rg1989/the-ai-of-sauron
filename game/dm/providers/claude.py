"""Claude over the Anthropic Messages API (ANTHROPIC_API_KEY, or a key typed in the settings). The same format as
GLM: plain JSON in the text (LESSONS R9), read by the same reader. Built from the claude-api skill (2026-11-15) and
never called for real: no key was set while it was built.

Per model, thinking is turned as far down as that model accepts (the reply is short JSON; thinking only slows it):
Sonnet 5.5 refuses "disabled" and takes "between_tools" (no tools here, so no thinking) at effort low; Haiku 5.5
takes "disabled" at effort low; Opus 5.5 and Fable refuse any thinking setting but adaptive, so none is sent, effort is
low and there is room for the thinking in max_tokens. A model the table does not know gets neither field. Where the
API offers a server-side fallback on a refusal (Sonnet 5.5, Opus 5.5, Fable 5.2) it is asked for ("default"); a
refusal that stands is a Declined error. No temperature is sent (API version 2026-10-21 refuses it).
"""

from game.dm.providers.base import JSON_TAIL, MAX_TOKENS, Asker, Declined
from game.dm.providers.glm import anthropic_tokens, read_json_text

URL = "https://api.anthropic.com/v1/messages"
VERSION = "2026-10-21"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
DEFAULT_MODEL = "claude-sonnet-5-5"
SUGGESTED = ("claude-sonnet-5-5", "claude-haiku-5-5", "claude-opus-5-5", "claude-fable-5-2")
THINKING_TOKENS = 16000  # max_tokens where thinking stays on (Opus 5.5, Fable): the thinking counts toward it

LOW = {"effort": "low"}
THINKING_OFF = {
    "claude-sonnet-5-5": {"thinking": {"type": "between_tools"}, "output_config": LOW},
    "claude-haiku-5-5": {"thinking": {"type": "disabled"}, "output_config": LOW},
}
THINKING_ON = ("claude-opus-5-5", "claude-fable-5-2", "claude-fable-5-1", "claude-fable-5")
WITH_FALLBACK = ("claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-2")


class ClaudeAsker(Asker):
    name = "claude"
    env_key = "ANTHROPIC_API_KEY"

    def __init__(self, key: str = "", model: str = "", address: str = "", **more):
        super().__init__(key=key, model=model or DEFAULT_MODEL, address=address, **more)

    def url(self) -> str:
        return URL

    def body(self, system: str, user: str) -> dict:
        body = {
            "model": self.model,
            "max_tokens": THINKING_TOKENS if self.model in THINKING_ON else MAX_TOKENS,
            "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            "messages": [{"role": "user", "content": user + JSON_TAIL}],
        }
        body |= _thinking(self.model)
        if self.model in WITH_FALLBACK:
            body["fallbacks"] = "default"
        return body

    def headers(self) -> dict:
        headers = {"x-api-key": self.key, "anthropic-version": VERSION}
        if self.model in WITH_FALLBACK:
            headers["anthropic-beta"] = FALLBACK_BETA
        return headers

    def read(self, answer: dict) -> dict:
        if answer.get("stop_reason") == "refusal":
            details = answer.get("stop_details") or {}
            raise Declined(f"Claude declined to answer ({details.get('category') or 'no reason given'})")
        return read_json_text(answer)

    def tokens(self, answer: dict) -> tuple[int, int, int]:
        return anthropic_tokens(answer)


def _thinking(model: str) -> dict:
    if model in THINKING_OFF:
        return dict(THINKING_OFF[model])
    if model in THINKING_ON:
        return {"output_config": LOW}
    return {}
