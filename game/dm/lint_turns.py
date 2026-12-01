"""In a fight the screen shows whose turn it is (the initiative strip and the turn bar): a line that tells who acts
next or whose turn it is ("Nina's turn", "your move", "the pie thieves are yours to handle", "Roman, ... what will
you do?") is refused, by the narrator or a figure. So is a question put to a hero by name ("Roman, what now?" during
Nina's turn, play-2), "Gorp is yours", and a hero addressed by name who is told something is theirs ("Roman, the
lane is yours: ...", rematch1 [89]). Outside a fight a choice for a named hero is the DM's job.

In a fight a foe does not ask the heroes a question: its turn comes by code and it attacks or flees before anyone
can answer (play-3 slice [32] "So, elf — fork or parley?", then Nib attacked).

    turn_problems(text, game) -> [problem]
    foe_question_problems(by, text, game) -> [problem]
"""

import re

from game.state.model import Game

CALLS = re.compile(
    r"\b\w+'s\s+(?:turn|go)\b(?!-)"
    r"|\byour\s+(?:turn|move|go)\b"
    r"|\b(?:yours|all yours)\s+to\s+(?:handle|deal with|take|answer|face)\b"
    r"|\b(?:over to you|you'?re up|up next|next up)\b"
    r"|\bwhat\s+(?:will|do|does|would|shall)\s+[\w ,']{1,40}?\s+do\b"
    r"|\b(?:acts?|goes|moves?)\s+(?:next|first)\b"
    r"|\b(?:whose|who's)\s+(?:turn|next)\b"
    r"|\bwhat\s+now\b",
    re.I,
)
PROBLEM = (
    "'{call}': in a fight the screen shows whose turn it is; never tell who acts next or whose turn it is. "
    "Tell what happens."
)
TAUNT = re.compile(
    r"^\s*(?:is\s+that\s+all(?:\s+you(?:'ve|’ve|\s+have)\s+got)?|"
    r"that(?:'s|’s)?\s+all|"
    r"(?:is\s+)?that\s+the\s+best\s+you\s+can\s+do|"
    r"you\s+call\s+that\s+[\w\s'’]{1,25}|"
    r"had\s+enough|afraid|scared|tired|too\s+slow|missed\s+me)\s*\?\s*$",
    re.I,
)
SENTENCE = re.compile(r"[^.!?]+[.!?]*")


def turn_problems(text: str, game: Game) -> list[str]:
    if game.fight is None:
        return []
    text = text or ""
    found = CALLS.search(text) or _figure_yours(text, game) or _asked_by_name(text, game) or _yours_by_name(text, game)
    return [PROBLEM.format(call=found.group(0))] if found else []


def _figure_yours(text: str, game: Game):
    """A figure standing here told as 'yours' ("Gorp is yours"), never plain phrases ("Victory is yours")."""
    names = [re.escape(part) for f in game.here() for part in f.name.split() if part[:1].isupper()]
    if not names:
        return None
    return re.search(rf"\b(?:{'|'.join(names)})\s+(?:is|are)\s+(?:all\s+)?yours\b", text)


def _hero_names(game: Game) -> str | None:
    """The heroes' first names as one regex group, or None when there is no hero."""
    names = [re.escape(f.name.split()[0]) for f in game.figures.values() if f.side == "hero" and f.name]
    return f"(?:{'|'.join(names)})" if names else None


def _asked_by_name(text: str, game: Game):
    """A question put to a hero by name: the hero's first name at the start of a piece, a comma, then a '?'."""
    names = _hero_names(game)
    if names is None:
        return None
    return re.search(rf"(?:^|[.!?;:—–]\s*){names}\s*,[^?]*\?", text)


def _yours_by_name(text: str, game: Game):
    """A hero addressed by first name at the start of a piece, a comma, then something that is or are theirs."""
    names = _hero_names(game)
    if names is None:
        return None
    owned = r"(?:\b(?:is|are)|'s|'re)\s+(?:(?:all|now|still)\s+){0,2}yours\b"  # "the lane's now yours"
    return re.search(rf"(?:^|[.!?;:—–]\s*){names}\s*,[^.!?;:]*?{owned}", text)


def foe_question_problems(by: str, text: str, game: Game) -> list[str]:
    fig = game.figures.get(by)
    if game.fight is None or fig is None or fig.side != "foe" or "?" not in (text or ""):
        return []
    questions = [s for s in SENTENCE.findall(text or "") if "?" in s]
    if questions and all(TAUNT.match(q) for q in questions):
        return []
    return [
        f"{fig.name} cannot wait for an answer in a fight (its turn comes next): no question; "
        "a shout, a boast or a demand instead."
    ]
