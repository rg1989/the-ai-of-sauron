"""Gemini over generateContent (GEMINI_API_KEY, or a key typed in the settings), with a JSON reply.

Built from Google's API reference read on 2026-11-15 (aistudio.google.com: POST /v1beta/models/{model}:generateContent,
the key in the x-goog-api-key header, generationConfig responseMimeType "application/json", maxOutputTokens and
thinkingConfig.thinkingLevel, the answer in candidates[0].content.parts[].text, promptFeedback.blockReason and
finishReason "SAFETY" for a refusal, usageMetadata for the tokens). The newer Interactions API is left alone: its raw
answer is not documented on the pages read. A part marked "thought" is the model's thinking and is skipped.
"""

import urllib.parse

from game.dm.providers.base import JSON_TAIL, Asker, Declined, Unparsable, count, json_object_in

BASE = "https://generativelanguage.googleapis.com/v1beta/models/"
DEFAULT_MODEL = "gemini-3.8-flash"  # stable Flash (aistudio.google.com/docs/models, 2026-11-15)
SUGGESTED = ("gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-4-hydrogen")
OUTPUT_TOKENS = 8000  # the thinking counts toward it
REFUSED = ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "RECITATION")


class GeminiAsker(Asker):
    name = "gemini"
    env_key = "GEMINI_API_KEY"

    def __init__(self, key: str = "", model: str = "", address: str = "", **more):
        super().__init__(key=key, model=model or DEFAULT_MODEL, address=address, **more)

    def url(self) -> str:
        return f"{BASE}{urllib.parse.quote(self.model, safe='')}:generateContent"

    def body(self, system: str, user: str) -> dict:
        return {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user + JSON_TAIL}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "maxOutputTokens": OUTPUT_TOKENS,
                "thinkingConfig": {"thinkingLevel": "low"},
            },
        }

    def headers(self) -> dict:
        return {"x-goog-api-key": self.key}

    def longer(self, body: dict, room: int) -> dict:
        config = body["generationConfig"]
        config["maxOutputTokens"] = max(config["maxOutputTokens"], room)
        return body

    def read(self, answer: dict) -> dict:
        blocked = (answer.get("promptFeedback") or {}).get("blockReason")
        if blocked:
            raise Declined(f"Gemini declined to answer ({blocked})")
        candidates = answer.get("candidates")
        if not isinstance(candidates, list) or not candidates or not isinstance(candidates[0], dict):
            raise Unparsable("no JSON object in reply (no candidates)")
        first = candidates[0]
        if first.get("finishReason") in REFUSED:
            raise Declined(f"Gemini declined to answer ({first['finishReason']})")
        parts = (first.get("content") or {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts if isinstance(p, dict) and not p.get("thought"))
        return json_object_in(text)

    def tokens(self, answer: dict) -> tuple[int, int, int]:
        usage = answer.get("usageMetadata") or {}
        made = count(usage.get("candidatesTokenCount")) + count(usage.get("thoughtsTokenCount"))  # both are billed
        return count(usage.get("promptTokenCount")), made, count(usage.get("cachedContentTokenCount"))
