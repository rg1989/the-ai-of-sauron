"""One Lyria track through the Gemini key: the old game's call, exactly (archive: code/dm/media/music.py generate;
code/dm/config.py GEMINI_API and MUSIC_MODEL): generateContent on lyria-3.5 with the prompt as the only part and
the key in x-goog-api-key; the track comes back as base64 inline data, written as it is (.mp3, as the old game
did). The API gives no price: PRICE_USD is the old project's estimate (Lyria 3.5, $0.08 a track; docs/spend.md
"gothic music").

    make(web, key, text) -> bytes      TrackFailed when the answer holds no audio
"""

import base64
import json

MODEL = "lyria-3.5"
API = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
PRICE_USD = 0.08
SERVICE = f"Gemini {MODEL} music"


class TrackFailed(Exception):
    pass


def make(web, key: str, text: str) -> bytes:
    body = {"contents": [{"parts": [{"text": text}]}]}
    head = {"Content-Type": "application/json", "x-goog-api-key": key}
    answer = json.loads(web.send("POST", API, head, json.dumps(body).encode()))
    first = (answer.get("candidates") or [{}])[0]
    for part in (first.get("content") or {}).get("parts", []):
        if "inlineData" in part:
            return base64.b64decode(part["inlineData"]["data"])
    reason = first.get("finishReason") or answer.get("promptFeedback") or "no reason given"
    raise TrackFailed(f"no audio in the answer ({reason})")
