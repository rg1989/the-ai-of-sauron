"""The bodies of requests (moved out of game/server/http.py): whether a request carries one, and a JSON object of it.

has_body(headers) -> bool
json_object(raw) -> dict     an empty body is {}; anything but a JSON object is Refused (400)
"""

import json

from game.table.errors import BAD_INPUT, Refused


def has_body(headers) -> bool:
    """The request carries a body (or claims one with a length that is not a number)."""
    if "Transfer-Encoding" in headers:
        return True
    return (headers.get("Content-Length") or "0").strip() != "0"


def json_object(raw: bytes) -> dict:
    """The body as a JSON object; an empty body is {}."""
    if not raw.strip():
        return {}
    try:
        body = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise Refused(BAD_INPUT, "That request was not JSON.") from None
    if not isinstance(body, dict):
        raise Refused(BAD_INPUT, "That request was not a JSON object.")
    return body
