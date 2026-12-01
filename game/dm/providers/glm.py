"""GLM over Z.AI's Anthropic-compatible Messages endpoint (flat subscription): the DM's default brain.

How to ask was measured with tools/dm_probe.py (numbers in docs/notes/dm-core.md): plain text that must be one JSON
object took a median 4.5 s and was valid 6/6; a forced `reply` tool call took 7.3 s (LESSONS R9). So the brain asks
for plain JSON; reply.py checks the shape either way. Thinking is off (GLM spent whole budgets thinking on long JSON).
"""

from game.dm.providers.base import FIRST_TRY, JSON_TAIL, MAX_TOKENS, Asker, Unparsable, count, json_object_in

ZAI_URL = "https://api.z.ai/api/anthropic/v1/messages"
DEFAULT_MODEL = "glm-5.3"  # the full model: it keeps the DM sliders far better than flash (owner, 2026-11-23)
SUGGESTED = ("glm-5.3", "glm-5.3-flash")  # both on the flat Coding Plan; flash is quicker


def read_json_text(answer: dict) -> dict:
    """The one JSON object in an Anthropic-format answer's text blocks (thinking and other blocks are ignored)."""
    blocks = answer.get("content")
    if not isinstance(blocks, list):
        raise Unparsable("no JSON object in reply")
    text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
    return json_object_in(text)


def anthropic_tokens(answer: dict) -> tuple[int, int, int]:
    usage = answer.get("usage") or {}
    given = count(usage.get("input_tokens"))
    return given, count(usage.get("output_tokens")), count(usage.get("cache_read_input_tokens"))


class GlmAsker(Asker):
    name = "glm"
    env_key = "ZAI_API_KEY"
    first_try = FIRST_TRY  # flat price: a slow first try is cut and asked again (play-3)

    def __init__(self, key: str = "", model: str = "", address: str = "", **more):
        super().__init__(key=key, model=model or DEFAULT_MODEL, address=address, **more)

    def url(self) -> str:
        return ZAI_URL

    def body(self, system: str, user: str) -> dict:
        return {
            "model": self.model,
            "max_tokens": MAX_TOKENS,
            "system": system,
            "messages": [{"role": "user", "content": user + JSON_TAIL}],
            "thinking": {"type": "disabled"},
        }

    def headers(self) -> dict:
        return {"Authorization": f"Bearer {self.key}", "anthropic-version": "2023-06-01"}

    def read(self, answer: dict) -> dict:
        return read_json_text(answer)

    def tokens(self, answer: dict) -> tuple[int, int, int]:
        return anthropic_tokens(answer)
