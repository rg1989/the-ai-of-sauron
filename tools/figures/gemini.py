"""One Gemini picture (the old project's dm/media/images.py call, as the lead's paint_figures.py made it):
generateContent, image only, 2K, at an aspect (a figure's painting 3:4, a scene card its own). The API gives no
price; the usage counts its tokens. The figure tool and the picture tool (tools/pictures) both call this one.

    paint(web, key, text, aspect="3:4") -> (image bytes, usage)     PaintFailed when the answer holds no picture
    service(aspect) -> "Gemini gemini-nano-banana-2.1 image, 2K, 16:9"   the spend file's service cell
    tokens_text(usage) -> "1680 image tokens, 900 thought tokens"
"""

import base64
import json

MODEL = "gemini-nano-banana-2.1"
API = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
# The aspect ratios generateContent takes for a picture.
ASPECTS = ("1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9")


class PaintFailed(Exception):
    pass


def service(aspect: str) -> str:
    return f"Gemini {MODEL} image, 2K, {aspect}"


SERVICE = service("3:4")  # a figure's painting


def paint(web, key: str, text: str, aspect: str = "3:4") -> tuple[bytes, dict]:
    body = {
        "contents": [{"parts": [{"text": text}]}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {"aspectRatio": aspect, "imageSize": "2K"},
        },
    }
    head = {"Content-Type": "application/json", "x-goog-api-key": key}
    answer = json.loads(web.send("POST", API, head, json.dumps(body).encode()))
    parts = (answer.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
    images = [part["inlineData"] for part in parts if "inlineData" in part and not part.get("thought")]
    if not images:
        raise PaintFailed(f"no picture in the answer: {json.dumps(answer)[:300]}")
    return base64.b64decode(images[-1]["data"]), answer.get("usageMetadata", {})


def tokens_text(usage: dict) -> str:
    image = usage.get("candidatesTokenCount", "?")
    thought = usage.get("thoughtsTokenCount", 0)
    return f"{image} image tokens, {thought} thought tokens"
