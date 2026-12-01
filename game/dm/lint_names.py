"""Lint rule: every capitalised name is somebody or somewhere real (a person of the act, a hero in play, a place or a
word of the act). The first word of a sentence is capitalised anyway, so it is judged only when it is used as a
name: introduced with a comma ("Bob, the baker's boy"), followed by a speaking or acting verb, or "the <kind>".
"""

from game.dm.scene import Scene
from game.dm.words import APPOSITIVE, bare, is_shouted, singular
from game.dm.words_who import (
    ACTOR_VERBS,
    COMMON_STARTS,
    HEADING_LENGTH,
    HEADING_WORDS,
    INVERSIONS,
    SPEAKING,
    STARTERS,
)

TITLE_SHARE = 0.6  # the clause after a heading is its title when this share of its words is capitalised


def is_heading(clause: list[str], previous: list[str]) -> bool:
    """ "Chapter Three" is a heading, and "The Chase" after it is its title: neither is a list of names."""
    if _starts_heading(clause):
        return True
    capitals = sum(1 for word in clause if word[:1].isupper())
    return _starts_heading(previous) and capitals >= TITLE_SHARE * len(clause)


def _starts_heading(clause: list[str]) -> bool:
    return 2 <= len(clause) <= HEADING_LENGTH and clause[0].lower() in HEADING_WORDS


def name_problems(clause: list[str], piece: str, scene: Scene) -> list[str]:
    """A capitalised word must be a person of the act, a hero in play, a place or a word of the act."""
    problems = []
    for at, token in enumerate(clause):
        for n, word in enumerate(token.split("-")):
            if not word or not word[0].isupper() or is_shouted(word) or scene.allows(word):
                continue
            if at == 0 and n == 0 and not first_is_name(clause, piece, scene):
                continue  # the first word of a sentence is capitalised anyway
            problems.append(
                f"'{bare(word)}' names someone who does not exist: only the BOARD and the cast are real; "
                "spawn a newcomer first."
            )
    return problems


def is_common(word: str, scene: Scene) -> bool:
    """A word that starts sentences without naming anyone: a pronoun, an inversion, an adverb, a thing, a kind."""
    low = bare(word).lower()
    fixed = STARTERS | INVERSIONS | COMMON_STARTS
    return low in fixed or low.endswith("ly") or singular(low) in scene.things or singular(low) in scene.kinds


def first_is_name(clause: list[str], piece: str, scene: Scene) -> bool:
    """'Scratch, a kobold, ...', 'Scratch squeaks', 'Scratch the kobold': a first word used as somebody's name."""
    if is_common(clause[0], scene):
        return False
    if APPOSITIVE.match(piece):
        return True  # "Bob, the baker's boy": the content's lower-case words do not excuse an introduction
    if len(clause) < 2 or bare(clause[0]).lower() in scene.common:
        return False  # "Bunting snaps over the square": the content writes "bunting" in lower case
    after = clause[1].lower()
    if after in SPEAKING or after in ACTOR_VERBS:
        return True
    return after == "the" and len(clause) > 2 and singular(clause[2]) in scene.kinds
