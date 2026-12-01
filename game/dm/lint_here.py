"""Lint rules about who acts here (narrator lines): a known person who is not standing here, a new creature of a
kind, and someone named only in the act's texts, said to act here now. A clause that speaks of another place or
time ("Far below, Snikk counts coppers") says nobody is here.
"""

from game.dm.lint_living import gone_problems, living_problems
from game.dm.scene import Scene
from game.dm.words import bare, comma_chunks, is_possessive, singular
from game.dm.words_who import (
    ACTING,
    ELSEWHERE_PAIRS,
    ELSEWHERE_WORDS,
    HIDING,
    INVERSIONS,
    MOTION_VERBS,
    MOTION_WINDOW,
    NEW_ONE,
    NUMBERS,
)


def here_problems(clause: list[str], piece: str, scene: Scene) -> list[str]:
    problems = kind_problems(clause, scene)
    if speaks_of_elsewhere(clause, scene):
        return problems
    for chunk in comma_chunks(piece):
        problems += absent_problems(chunk, scene)
        problems += unknown_actor_problems(chunk, scene)
        problems += living_problems(chunk, scene)
        problems += gone_problems(chunk, scene)
    return problems


def speaks_of_elsewhere(clause: list[str], scene: Scene) -> bool:
    """Another place or time: "far below", "back in", "long ago", or another zone's name."""
    low = [bare(w).lower() for w in clause]
    if ELSEWHERE_WORDS & set(low) or scene.other_zones & set(low):
        return True
    return any(pair in ELSEWHERE_PAIRS for pair in zip(low, low[1:], strict=False))


def absent_problems(chunk: list[str], scene: Scene) -> list[str]:
    """A known person not standing here, said to do something here now ("Maple arrives", "In walks Maple")."""
    problems = []
    for at, word in enumerate(chunk):
        nxt = chunk[at + 1] if at + 1 < len(chunk) else ""
        if not word[0].isupper() or is_possessive(word, nxt):
            continue
        name = scene.absent_name(bare(word))
        if name and (_acts_after(chunk, at, MOTION_VERBS) or _inverted(chunk, at)):
            problems.append(f"{name} is not here: speak of them as elsewhere, or leave them out.")
    return problems


def _acts_after(chunk: list[str], at: int, verbs: frozenset) -> bool:
    window = [w.lower() for w in chunk[at + 1 : at + 1 + MOTION_WINDOW]]
    return any(w in verbs for w in window) or "here" in window


def _inverted(chunk: list[str], at: int) -> bool:
    """ "In walks Maple": a motion verb right before the name, after an inversion word or at the start."""
    if at < 1 or chunk[at - 1].lower() not in MOTION_VERBS:
        return False
    return at == 1 or chunk[at - 2].lower() in INVERSIONS


def kind_problems(clause: list[str], scene: Scene) -> list[str]:
    """A creature of a kind: 'another kobold', 'two more kobolds', more than stand here, or one said to hide."""
    low = [w.lower() for w in clause]
    problems = []
    for at, word in enumerate(low):
        kind = scene.kinds.get(singular(word))
        if kind is None:
            continue
        if _is_new(low, at, scene.count_of(kind)):
            problems.append(f"A new {kind} is not on the BOARD: spawn it first, or name the {kind} that is here.")
        elif scene.count_of(kind) == 0 and _acts_after(clause, at, ACTING):
            problems.append(f"No {kind} is here on the BOARD: spawn one first, or leave it out.")
    return problems


def _is_new(low: list[str], at: int, here: int) -> bool:
    before = low[at - 1] if at > 0 else ""
    if before in NEW_ONE or NUMBERS.get(before, 0) > here:
        return True
    hides = any(w in HIDING for w in low[at + 1 : at + 3])
    return before in ("a", "an") and hides  # the ones here are named on the BOARD; one hiding is new


def unknown_actor_problems(chunk: list[str], scene: Scene) -> list[str]:
    """Someone named only in the act's texts (a quest, a place's owner), said to act here: 'Penny waves'."""
    problems = []
    at = 0
    while at < len(chunk):
        end = _run_end(chunk, at)
        if end > at and _acting_at(chunk, end):
            problems += _run_problem(chunk[at:end], scene)
        at = max(end, at + 1)
    return problems


def _run_end(chunk: list[str], at: int) -> int:
    """The end of the run of capitalised words starting at at (at itself when it is not capitalised)."""
    end = at
    while end < len(chunk) and chunk[end][:1].isupper():
        end += 1
    return end


def _acting_at(chunk: list[str], at: int) -> bool:
    """The word at (or the one after a -ly adverb) is something a person does."""
    if at >= len(chunk):
        return False
    word = chunk[at].lower()
    if word.endswith("ly") and at + 1 < len(chunk):
        word = chunk[at + 1].lower()
    return word in ACTING


def _run_problem(run: list[str], scene: Scene) -> list[str]:
    words = [part.lower() for token in run for part in bare(token).split("-")]
    if any(w in scene.here_parts or w in scene.known_parts for w in words):
        return []  # someone here, or someone known (absent_problems speaks of them)
    if not any(w in scene.mentionable for w in words):
        return []
    named = " ".join(bare(token) for token in run if token.lower() != "the")
    return [
        f"'{named}' is not on the BOARD: only figures standing here act here; spawn a newcomer or speak of them "
        "as elsewhere."
    ]
