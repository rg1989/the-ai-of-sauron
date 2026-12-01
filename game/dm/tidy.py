"""Tidy a line's text before it is spoken (play-3 hand [21]: "...Start there, do read the board —"; slice [68]:
"That was a relocation fee!)").

    tidy(text) -> text    an unmatched bracket goes; a line that breaks off on a dash ends at its last whole
                          sentence, or, with none, on a full stop
"""

import re

TRAILING_DASH = re.compile(r"\s*[—–-]+\s*$")
SENTENCE_END = re.compile(r"(?<!\bMr)(?<!\bMs)(?<!\bDr)(?<!\bSt)(?<!\bMrs)(?<!\bProf)[.!?…][\"'”’)]*\s")


def tidy(text: str) -> str:
    text = _brackets(text.strip())
    if TRAILING_DASH.search(text):
        text = _broken_off(TRAILING_DASH.sub("", text))
    return text


def _broken_off(text: str) -> str:
    """The text up to its last whole sentence; with none, the fragment closed with a full stop."""
    ends = [m.end() for m in SENTENCE_END.finditer(text)]
    if ends:
        return text[: ends[-1]].strip()
    return text if text[-1:] in ".!?…" else text.rstrip(",;: ") + "."


def _brackets(text: str) -> str:
    """Drop a closing bracket with no opening one before it, and an opening one that is never closed."""
    out, opened = [], []
    for ch in text:
        if ch == ")" and not opened:
            continue
        if ch == "(":
            opened.append(len(out))
        elif ch == ")":
            opened.pop()
        out.append(ch)
    for at in reversed(opened):
        del out[at]
    return re.sub(r"\s{2,}", " ", "".join(out)).strip()
