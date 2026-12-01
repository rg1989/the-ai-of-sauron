"""Mending the brain's most common JSON slips: a double quote inside a string left unescaped ("He said "mine""),
and a comma before a closing bracket ({"mood": "",}).

loads_mended(text) -> the parsed value, or raises json.JSONDecodeError. On "Expecting ',' delimiter" (or ':'), the
last quote before the error ended a string too early: it is escaped. On "Expecting property name" or "Expecting
value" right after a comma, the comma goes. The text is parsed again, up to MAX_MENDS times. Play-1 lost four replies
to the quotes (each cost a second brain call, twice the whole answer); fix-1 one to a trailing comma.
"""

import json
import re

MAX_MENDS = 12
MENDABLE = ("Expecting ',' delimiter", "Expecting ':' delimiter")
AFTER_COMMA = ("Expecting property name enclosed in double quotes", "Expecting value")
KEY_AHEAD = re.compile(r'"[^"\\\n]*"\s*:')
BARE_KEY_AHEAD = re.compile(r"[A-Za-z_]\w*\s*:")


def loads_mended(text: str):
    for _ in range(MAX_MENDS):
        try:
            return json.loads(text)
        except json.JSONDecodeError as error:
            mended = _mend(text, error)
            if mended is None:
                raise
            text = mended
    return json.loads(text)


def _mend(text: str, error: json.JSONDecodeError) -> str | None:
    comma = _trailing_comma(text, error)
    if comma >= 0:
        return text[:comma] + text[comma + 1 :]
    quote = _early_quote(text, error)
    if quote >= 0:
        return text[:quote] + "\\" + text[quote:]
    return None


def _trailing_comma(text: str, error: json.JSONDecodeError) -> int:
    """The index of a comma right before a closing bracket, where the error stands; else -1."""
    if error.msg.startswith("Illegal trailing comma") and text[error.pos : error.pos + 1] == ",":
        return error.pos  # Python 3.13 names it and points at the comma
    if error.msg not in AFTER_COMMA:
        return -1
    if text[error.pos : error.pos + 1] not in ("}", "]"):
        return -1
    before = text[: error.pos].rstrip()
    return len(before) - 1 if before.endswith(",") else -1


def _early_quote(text: str, error: json.JSONDecodeError) -> int:
    """The index of the quote that closed a string too early, or -1 when the error is of another kind."""
    if error.msg in AFTER_COMMA:
        return _quote_before_comma(text, error)
    if error.msg not in MENDABLE:
        return -1
    if error.msg == "Expecting ',' delimiter" and KEY_AHEAD.match(text, error.pos):
        return -1  # a missing comma before the next key: never silently eat that key into the string
    quote = text.rfind('"', 0, error.pos)
    if quote <= 0 or text[quote - 1] == "\\":
        return -1
    between = text[quote + 1 : error.pos]
    if between.strip():
        return -1  # something other than blanks after it: not a string that ended early
    return quote


def _quote_before_comma(text: str, error: json.JSONDecodeError) -> int:
    """'{"text": "He said "no", then left"}': the quote right before ',' closed the string too early."""
    if BARE_KEY_AHEAD.match(text, error.pos):
        return -1
    before = text[: error.pos].rstrip()
    if not before.endswith(","):
        return -1
    head = before[:-1].rstrip()
    quote = len(head) - 1
    if quote <= 0 or head[quote] != '"' or head[quote - 1] == "\\":
        return -1
    return quote
