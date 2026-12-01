"""OpenAI over Chat Completions (OPENAI_API_KEY, or a key typed in the settings), and Custom: the same code at any
OpenAI-compatible address the host types (Ollama, LM Studio, OpenRouter), with a key that may be empty.

Built from OpenAI's API reference read on 2026-11-15 (developers.openai.com: POST /v1/chat/completions,
`max_completion_tokens` in place of the deprecated `max_tokens`, JSON mode `response_format: {"type": "json_object"}`
which needs the word JSON in a message, `choices[0].message.content` / `.refusal`, `finish_reason` "content_filter")
and never called for real: no key was set while it was built. No `reasoning_effort` is sent: its support varies by
model and an unsupported field would fail every call.

Custom asks in the plainest form every such server takes: `max_tokens`, no response_format (LM Studio takes only
json_schema), plain JSON checked by game/dm/reply.py as for GLM (LESSONS R9).
"""

from game.dm.providers.base import JSON_TAIL, MAX_TOKENS, Asker, Declined, Unparsable, count, json_object_in

URL = "https://api.openai.com/v1/chat/completions"
DEFAULT_MODEL = "gpt-6.1-terra"  # "a fast, efficient model" (developers.openai.com/api/docs/models, 2026-11-15)
SUGGESTED = ("gpt-6.1-terra", "gpt-6-luna", "gpt-6.1-sol", "gpt-6-astra")
ROUTE = "/chat/completions"


class OpenAIAsker(Asker):
    name = "openai"
    env_key = "OPENAI_API_KEY"
    default_model = DEFAULT_MODEL

    def __init__(self, key: str = "", model: str = "", address: str = "", **more):
        super().__init__(key=key, model=model or self.default_model, address=address, **more)

    def url(self) -> str:
        return URL

    def body(self, system: str, user: str) -> dict:
        return {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user + JSON_TAIL}],
            "max_completion_tokens": MAX_TOKENS,
            "response_format": {"type": "json_object"},
        }

    def headers(self) -> dict:
        return {"Authorization": f"Bearer {self.key}"}

    def read(self, answer: dict) -> dict:
        choices = answer.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            raise Unparsable("no JSON object in reply (no choices)")
        message = choices[0].get("message") or {}
        if message.get("refusal") or choices[0].get("finish_reason") == "content_filter":
            raise Declined(f"{self.name} declined to answer ({message.get('refusal') or 'content filter'})")
        text = message.get("content")
        if not isinstance(text, str):
            raise Unparsable("no JSON object in reply (no content)")
        return json_object_in(text)

    def tokens(self, answer: dict) -> tuple[int, int, int]:
        usage = answer.get("usage") or {}
        cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
        return count(usage.get("prompt_tokens")), count(usage.get("completion_tokens")), count(cached)


class CustomAsker(OpenAIAsker):
    name = "custom"
    env_key = ""
    default_model = ""

    def missing(self) -> str | None:
        if not self.address.startswith(("http://", "https://")):
            return "Custom has no address (http://... or https://...)"
        return None if self.model else "Custom has no model"

    def url(self) -> str:
        base = self.address.rstrip("/")
        return base if base.endswith(ROUTE) else base + ROUTE

    def body(self, system: str, user: str) -> dict:
        return {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user + JSON_TAIL}],
            "max_tokens": MAX_TOKENS,
        }

    def headers(self) -> dict:
        return {"Authorization": f"Bearer {self.key}"} if self.key else {}
