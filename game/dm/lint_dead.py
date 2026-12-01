"""The death rule of a slay act (game/dm/lint_shown.py calls it; the twin of the capture rule for pages): a figure
standing on the board here told as dead, dying, slain, destroyed or laid to rest is refused. turn.py lints each line
against the state after the steps before it, so the attack or catch step that ends a creature comes first and the
line after it passes (the figure is gone from the board by then). A hero is never told dead (one at 0 HP is down and
bleeding).

The figure told is the one named as the subject ("Nib falls dead", "Nib and Gorp are dead", "Nib's dead!") or the
one slain ("Roman slays Nib", "Nina lays Nib to rest"). The dead of the story's past pass: "his brother died", "the
dead in the churchyard", "Nib's dead wife" name nobody standing here as dead.

    dead_problems(piece, scene) -> [problem]
"""

import re

from game.dm.scene import Scene
from game.rules import defeat

NAMES = r"[A-Z]\w*(?:(?:,\s*|,?\s+and\s+)[A-Z]\w*)*"
CLAUSE_END = r"(?=\s*(?:[!.,;:?]|$))"  # "Nib's dead!", not "Nib's dead wife"
DEAD_SUBJECT = re.compile(
    rf"\b(?P<names>{NAMES})(?:\s+(?:both|all))?(?:"
    r"\s+(?:is|are)\s+(?:(?:now|finally|already|quite)\s+)?(?:dead|slain|killed|destroyed|laid\s+to\s+rest|no\s+more)\b"
    rf"|['’](?:s|re)\s+(?:dead|slain|destroyed){CLAUSE_END}"
    r"|\s+(?:falls?|fell|drops?|dropped|lies|lie|lay|goes|go|went|slumps?|slumped)\s+(?:down\s+)?dead\b"
    r"|\s+(?:dies|died|perishes|perished|expires|expired)\b"
    r"|\s+(?:crumbles?|crumbled|turns?|turned)\s+(?:in)?to\s+(?:dust|ash|ashes)\b"
    r")"
)
DEAD_OBJECT = re.compile(
    r"\b(?:slays?|slew|kills?|killed|destroys?|destroyed)\s+(?P<slain>[A-Z]\w*)(?![\w'’])"
    r"|\b(?:lays?|laid|puts?)\s+(?P<rested>[A-Z]\w*)\s+to\s+rest\b"
)


def dead_problems(piece: str, scene: Scene) -> list[str]:
    reason = defeat.words("slay")["death"]
    told = {fig.id: fig for fig in _subjects(piece, scene) + _objects(piece, scene) if fig is not None}
    return [reason.format(name=fig.name) for fig in told.values()]


def _subjects(piece: str, scene: Scene) -> list:
    told = []
    for found in DEAD_SUBJECT.finditer(piece):
        names = found["names"]
        named = re.findall(r"[A-Z]\w*", names)
        if " and " not in names:
            named = named[-1:]  # "Roman, Nib is dead": Roman is spoken to
        told += [scene.figure_named(name) for name in named]
    return told


def _objects(piece: str, scene: Scene) -> list:
    return [scene.figure_named(found["slain"] or found["rested"]) for found in DEAD_OBJECT.finditer(piece)]
