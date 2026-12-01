"""Lint rule (narrator lines): a figure said to stand beside a hero, at a hero's side, or at a named place must be
within NEAR_SQUARES of it. "at" and "by" mean standing there only after a standing verb ("waits at", "lurks by") or
right after the figure's name ("Gorp, by the old well"): "throws a pie at the well" aims from afar.

A figure told heading toward a named place it already stands at ("Gorp backs toward Well Lane" in Well Lane, play-3
slice [124]) is refused too: within THERE_SQUARES of it.
"""

from game.dm.scene import Scene
from game.dm.words import NEAR_SQUARES, NEAR_WORDS, SIDE_WORDS, bare, is_possessive
from game.dm.words_who import LOOKING, MOTION_VERBS, STAND_VERBS
from game.rules.grid import distance

THERE_SQUARES = 2
TOWARD = frozenset("toward towards".split())


def near_problems(clause: list[str], scene: Scene) -> list[str]:
    low = [w.lower() for w in clause]
    problems = []
    for at in range(len(low)):
        target = _target(clause, low, at, scene)
        if target is None:
            continue
        label, cells = target
        if low[at] in TOWARD:
            problems += _already_there(clause, at, scene, label, cells)
            continue
        for fig in scene.subjects_before(clause, at):
            far = min(distance(fig.cell, cell) for cell in cells)
            if far > NEAR_SQUARES:
                problems.append(f"{fig.name} is not near {label} ({far} squares away): walk them there first.")
    return problems


def _target(clause: list[str], low: list[str], at: int, scene: Scene):
    """What the words at `at` say a figure stands close to: (label, squares), or None."""
    word = low[at]
    beside = word in NEAR_WORDS or low[at : at + 2] == ["next", "to"]
    if beside:
        if at > 0 and low[at - 1] in LOOKING:
            return None
        start = at + (2 if word == "next" else 1)
        return _figure_at(clause, start, scene, beside=True) or scene.place_at(clause[start:])
    if word in TOWARD and not (at > 0 and low[at - 1] in LOOKING):
        return scene.place_at(clause[at + 1 :]) or _place_by_last_word(clause[at + 1 :], scene)
    if word == "to" and _moves_before(low, at):
        return scene.place_at(clause[at + 1 :]) or _place_by_last_word(clause[at + 1 :], scene)
    if word not in ("at", "by"):
        return None
    side = _figure_at(clause, at + 1, scene, beside=False)
    if side is not None:
        return side  # "at Roman's side"
    if _stands_before(clause, low, at, scene):
        return scene.place_at(clause[at + 1 :])
    return None


def _already_there(clause: list[str], at: int, scene: Scene, label: str, cells) -> list[str]:
    return [
        f"{fig.name} already stands at {label}: never tell them heading toward it."
        for fig in scene.subjects_before(clause, at)
        if min(distance(fig.cell, cell) for cell in cells) <= THERE_SQUARES
    ]


def _figure_at(clause: list[str], start: int, scene: Scene, beside: bool):
    """'beside Roman' (beside=True), or "Roman's side" after at/by: that figure and its square."""
    rest = clause[start:]
    if not rest:
        return None
    fig = scene.figure_named(bare(rest[0]))
    if fig is None:
        return None
    side = is_possessive(rest[0]) and len(rest) > 1 and rest[1].lower() in SIDE_WORDS
    return (fig.name, [fig.cell]) if beside or side else None


def _stands_before(clause: list[str], low: list[str], at: int, scene: Scene) -> bool:
    """A standing verb (past one -ly adverb) or the figure's own name right before at/by."""
    if at == 0:
        return False
    before = low[at - 1]
    if before.endswith("ly") and at >= 2:
        before = low[at - 2]
    return before in STAND_VERBS or scene.figure_named(bare(clause[at - 1])) is not None


MOVES_TO = MOTION_VERBS | frozenset(
    "bounces bouncing skips skipping scuttles scuttling pads padding heads heading goes going walks scoots scooting "
    "trundles trundling darts darting zips zipping".split()
)
ON_THE_WAY = frozenset("back over up down off across straight right".split())


def _moves_before(low: list[str], at: int) -> bool:
    """A verb of moving right before "to", past one word such as back, over or up."""
    before = low[at - 1] if at >= 1 else ""
    if before in ON_THE_WAY and at >= 2:
        before = low[at - 2]
    return before in MOVES_TO


def _place_by_last_word(words: list[str], scene: Scene):
    """A place named by the last word of its name ("the well rope": the old well): every square of such places."""
    low = [bare(w).lower() for w in words if w.lower() not in ("the", "a", "an", "his", "her", "their")]
    if not low:
        return None
    cells = [cell for name, cell in scene.places if name[-1] == low[0]]
    names = sorted({" ".join(name) for name, _ in scene.places if name[-1] == low[0]})
    return (f"the {names[0]}", cells) if cells else None
