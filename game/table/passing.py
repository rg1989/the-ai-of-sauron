"""Pass words: is_pass(text) says whether a player ends their turn (SPEC section 5).

Code checks these before the DM sees the message. The text is cut into pieces at punctuation; every piece must be
a pass phrase or a filler ("ok", "please", "go on"), and at least one a pass phrase. So "I pass" passes and "I pass
the pie to Nina" does not, and "I'm done talking to you, die!" stays a message for the DM.

A bare "wait" is never a pass ("Wait!" stops the table; "I wait" passes). A bare "nothing" shouted ("Nothing!") is
an exclamation, not an answer, so it stays a message too. A bare "next" passes: the brief lists it, and players say
it to move the table on.
"""

import re

_ME = r"(?:i |i'm |i am |i'll |i will )?"
_TURN = r"(?: (?:on )?my turn| (?:the )?turn| this turn)?"
_TO = r"(?: to \w+)?"
_NOW = r"(?: for now| for me| this turn| this round)?"

_WITH_TURN = r"(?: with (?:my |this |the )?turn)?"

PASS_PHRASES = [
    rf"{_ME}(?:pass|passing|skip|skipping|end|ending){_TURN}{_TO}{_NOW}",
    rf"{_ME}(?:end|pass) (?:of )?(?:my |the )?turn{_TO}",
    r"end of (?:my |the )?turn",
    rf"{_ME}(?:done|finished){_WITH_TURN}{_NOW}",
    rf"that's (?:it|all){_NOW}",
    r"my turn is (?:over|done)",
    r"next",
    r"nothing",
    rf"{_ME}do nothing{_NOW}",
    rf"(?:i |i'll |i will |i just |i'll just )wait{_NOW}",
]
FILLERS = {
    "ok",
    "okay",
    "please",
    "go on",
    "thanks",
    "thank you",
    "well",
    "um",
    "uh",
    "er",
    "erm",
    "so",
    "yes",
    "right",
}
LEADING = ("ok ", "okay ", "well ", "um ", "uh ", "er ", "erm ", "so ")
TRAILING = (" please", " thanks", " thank you")

_PASS = re.compile("|".join(f"(?:{p})" for p in PASS_PHRASES))
_PIECES = re.compile(r"[.,!?;:]+")


def _normal(text: str) -> str:
    text = text.lower().replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def _strip_filler(piece: str) -> str:
    """Drop a leading "ok" or "uh" and a trailing "please" glued to the phrase ("uh i pass", "end turn please")."""
    for word in LEADING:
        if piece.startswith(word):
            piece = piece[len(word) :]
            break
    for word in TRAILING:
        if piece.endswith(word):
            return piece[: -len(word)]
    return piece


def _shouted_nothing(text: str) -> bool:
    """'Nothing!' alone is an exclamation, not an answer."""
    return _normal(text).strip(" !") == "nothing" and "!" in text


def is_pass(text: str) -> bool:
    if _shouted_nothing(text):
        return False
    pieces = [p.strip() for p in _PIECES.split(_normal(text))]
    pieces = [_strip_filler(p) for p in pieces if p]
    if not pieces:
        return False
    found = False
    for piece in pieces:
        if _PASS.fullmatch(piece):
            found = True
        elif piece not in FILLERS:
            return False
    return found
