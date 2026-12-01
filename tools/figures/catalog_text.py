"""One entry of content/catalog/figures.json written into the file's text, so every other entry stays as people
wrote it (some keep their lists on one line). A new entry goes at the end; an old one is replaced where it is.

    put(text, key, entry) -> the new text            ValueError when the text is not a JSON object
"""

import json

INDENT = " "  # the catalogue's own indent: one space a level


def put(text: str, key: str, entry: dict) -> str:
    book = json.loads(text)
    if not isinstance(book, dict):
        raise ValueError("the catalogue is not a JSON object")
    value = json.dumps(entry, indent=1).replace("\n", "\n" + INDENT)
    if key in book:
        start, end = _value_span(text, key)
        return text[:start] + value + text[end:]
    body = text.rstrip()
    if not body.endswith("}"):
        raise ValueError("the catalogue does not end in }")
    inside = body[:-1].rstrip()
    comma = "," if book else ""
    return f"{inside}{comma}\n{INDENT}{json.dumps(key)}: {value}\n}}\n"


def _value_span(text: str, key: str) -> tuple[int, int]:
    """Where the top-level value of `key` starts and ends in the text."""
    decoder = json.JSONDecoder()
    at = 1
    while True:
        at = _skip(text, at)
        name, at = decoder.raw_decode(text, at)
        at = _skip(text, at)
        at = _skip(text, at + 1)  # the colon
        value_start = at
        _value, at = decoder.raw_decode(text, at)
        if name == key:
            return value_start, at
        at = _skip(text, at) + 1  # the comma


def _skip(text: str, at: int) -> int:
    while text[at] in " \t\r\n":
        at += 1
    return at
