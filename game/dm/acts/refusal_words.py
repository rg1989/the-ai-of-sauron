"""A player's words that refuse an interlude (game/dm/acts/interlude.py), told from a passing negative.

    refuses(said) -> bool

A line refuses the scene or the person when a clause of it (cut at . ! ? ; : , dashes and quotes) begins with or
is only a word of refusal: no, stop, don't, not now, enough, wait, leave me, get off, let go; or when it says the
player or the hero does not want it, will not, pulls away, pushes away, walks away, changes their mind, is not
ready, would rather not. A negative about something else passes: "no teeth", "do not flinch", "no candle",
"nobody will hear". The words after a refusal word that make it a passing one are short lists below (what the
negative is about); anything not in them is a refusal: when in doubt the rule protects the player.
"""

import re

CLAUSES = re.compile(r"[.!?;:,\"“”«»()]+|\s[-–—]+\s|—|–")
LEAD = re.compile(r"^(?:(?:and|but|so|then|oh|ah|please|just|now|look|listen|sorry|i'm sorry)\s+)+")

# "no" at a clause's start refuses when the next word is one of these (or nothing): "No, please", "No more",
# "No, I...". Before a thing ("no teeth", "no candle", "no one") it is a passing negative.
NO_REFUSES = {
    "no", "please", "stop", "don't", "dont", "do", "not", "never", "i", "i'm", "im", "we", "you", "wait", "more",
    "thanks", "thank", "way", "means", "this", "that", "enough", "sir", "my", "lady", "it", "nope", "thats",
    "that's", "leave", "get", "let",
}  # fmt: skip
# "don't" / "do not" at a clause's start passes before these: an encouragement ("Don't stop", "Don't be afraid").
DONT_PASSES = {
    "stop", "flinch", "worry", "fear", "be", "hesitate", "hold", "look", "let", "leave", "go", "pull", "mind",
    "laugh", "wake", "bite", "rush", "hurry", "keep", "make", "say", "tell", "think", "blow", "move", "speak",
}  # fmt: skip
# "stop" at a clause's start passes before these: "Stop talking and kiss me".
STOP_PASSES = {"talking", "teasing", "worrying", "hiding", "pretending", "thinking", "waiting", "hesitating",
               "fighting", "laughing", "wasting", "apologising", "apologizing", "staring"}  # fmt: skip
WAIT_PASSES = {"for", "until", "upstairs", "up", "till"}
ENOUGH_PASSES = {"talk", "talking", "words", "waiting"}
NO_MORE_PASSES = ENOUGH_PASSES | STOP_PASSES | {"secrets", "games", "delays", "excuses", "questions"}
# "I will not" / "I won't" passes before these: "I won't let go", "I will not flinch".
WONT_PASSES = {
    "flinch", "fear", "hurt", "harm", "bite", "tell", "judge", "leave", "let", "run", "stop", "hide", "look",
    "break", "ask", "wake", "regret", "rush", "hurry", "forget", "waste", "wait", "be", "say", "keep", "go",
}  # fmt: skip

# Anywhere in the line: the player or the hero refuses the scene or the person.
ANYWHERE = re.compile(
    r"\bnot (?:now|tonight|like this|yet)\b"
    r"|\bleave me (?:alone|be)\b|\bget off\b|\bget away\b|\bgo away\b|\bback off\b"
    r"|\blet me go\b|\blet go of me\b"
    r"|\bkeep (?:your|his|her|their) hands off\b|\bhands off me\b"
    r"|\b(?:pull|pulls|pulled|pulling|draw|draws|drew) (?:away|free|back(?! (?:the|a|an|her|his|my|our|their)\b))\b"
    r"|\b(?:push|pushes|pushed|pushing|shove|shoves|shoved) (?:\w+ )?(?:away|off)\b"
    r"|\b(?:walk|walks|walked|walking) (?:away|out)\b|\b(?:turn|turns|turned|turning) away\b"
    r"|\b(?:back|backs|backed|backing) away\b|\b(?:step|steps|stepped|stepping) (?:back|away)\b"
    r"|\bchang(?:e|es|ed|ing) (?:my|his|her|their|our) minds?\b"
    r"|\bchange the subject\b|\b(?:let's|let us|we) move on\b"
    r"|\bnot ready\b|\brather not\b|\b(?:can't|cannot|can not) do this\b"
    r"|\bnot in the mood\b|\bfade to black\b"
    r"|\b(?:i|we|he|she)(?: \w+ly)? declin(?:e|es|ed)\b"
    r"|\bstop it\b|\bstop this\b|\bstop that\b|\bplease stop\b"
    r"|(?<!don't )(?<!dont )(?<!not )(?<!never )\b(?:(?:need|needs|want|wants|have|has|ought|time) to"
    r"|(?:should|must|'d better|had better|let's|let us)) stop\b"
    r"(?! (?:talking|teasing|worrying|hiding|pretending|thinking|waiting|hesitating|fighting|laughing|wasting"
    r"|apologising|apologizing|staring)\b)"
    r"|\bsleep alone\b"
    r"|\b(?:say|says|said|whisper|whispers|whispered) no\b|\b(?:tell|tells|told) (?:her|him|them) no\b"
)
NO_MORE = re.compile(r"\bno more\b ?(\w*)")
HEAD_SHAKE = re.compile(r"\b(?:shake|shakes|shook|shaking) (?:my|his|her|their) head\b(.*)")
SHAKE_PASSES = re.compile(
    r"^ (?:in (?:disbelief|wonder|amazement|amusement|awe)|with a (?:smile|laugh|grin|chuckle)"
    r"|laughing|smiling|grinning|chuckling|fondly|playfully|softly"
    r"|and (?:smile|smiles|laugh|laughs|grin|grins|kiss|kisses|pull|pulls|draw|draws|hold|holds))\b"
)
OWN_BED = re.compile(r"\b(?:my|his|her|their) own (?:room|bed)\b")
INVITE_BED = re.compile(r"\b(?:come|join|follow|share|bring|lead|stay with me|sleep with me)\b")
DONT_WANT = re.compile(r"\b(?:don't|dont|do not|doesn't|does not|didn't|did not|won't|will not) want\b(.*)")
# "I don't want this night to end", "I don't want to stop": the wish not to stop is no refusal.
WANT_PASSES = re.compile(
    r"^ (?:(?:you|this|it|the night|this night|tonight|her|him|them) )?to (?:end|stop|wait|let go|leave|sleep alone"
    r"|be alone|go (?:home|away|back))\b"
)
WONT = re.compile(r"\b(?:i|we|he|she)(?: will not|'ll not| won't| wont)\b ?(\w*)")


def refuses(said: str) -> bool:
    text = _plain(said)
    if ANYWHERE.search(text) or _dont_want(text) or _wont(text) or _no_more(text) or _head_shake(text):
        return True
    if _own_bed(text):
        return True
    return any(_clause_refuses(clause) for clause in _clauses(text))


def _plain(said: str) -> str:
    text = str(said or "").lower().replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", text)


def _clauses(text: str) -> list[list[str]]:
    out = []
    for part in CLAUSES.split(text):
        words = LEAD.sub("", part.strip()).split()
        if words:
            out.append(words)
    return out


def _dont_want(text: str) -> bool:
    return any(not WANT_PASSES.match(found.group(1)) for found in DONT_WANT.finditer(text))


def _wont(text: str) -> bool:
    return any(found.group(1) not in WONT_PASSES for found in WONT.finditer(text))


def _no_more(text: str) -> bool:
    return any(found.group(1) not in NO_MORE_PASSES for found in NO_MORE.finditer(text))


def _head_shake(text: str) -> bool:
    return any(not SHAKE_PASSES.match(found.group(1)) for found in HEAD_SHAKE.finditer(text))


def _own_bed(text: str) -> bool:
    """'her own room' or 'to my own bed' refuses unless the clause invites them there ('Come to my own bed')."""
    for found in OWN_BED.finditer(text):
        before = CLAUSES.split(text[: found.start()])[-1]
        if not INVITE_BED.search(before):
            return True
    return False


def _clause_refuses(words: list[str]) -> bool:
    first, rest = words[0], words[1:]
    after = rest[0] if rest else ""
    if words[:2] == ["no", "more"]:
        return (words[2] if len(words) > 2 else "") not in NO_MORE_PASSES
    if first == "no":
        return after in NO_REFUSES or not after
    if first in ("don't", "dont"):
        return after not in DONT_PASSES
    if words[:2] == ["do", "not"]:
        return (words[2] if len(words) > 2 else "") not in DONT_PASSES
    if first == "stop":
        return after not in STOP_PASSES
    if first == "wait":
        return after not in WAIT_PASSES
    if first == "enough":
        return after not in ENOUGH_PASSES
    if first == "leave" and after == "me" or first == "let" and after == "go":
        return True
    return words[:2] in (["not", "here"], ["i", "stop"]) and len(words) == 2
