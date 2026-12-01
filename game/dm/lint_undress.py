"""Inside an interlude of a mature act (docs/notes/mature.md, point 6) the narrator may tell undress and a bed: the
held-and-worn rule and the lying-around rule (game/dm/lint_things.py) do not refuse a word of clothing taken off or
of a bed while the interlude is open. Every other word they know (a sword, a pie, a key) is refused as before, and
every other rule holds; outside an interlude nothing changes (the figures stay clothed on the board).

    UNDRESS, BED                            the words let through, singular
    for_things(scene, game) -> Scene        the scene those two rules read: without these words in an interlude
"""

from dataclasses import replace

from game.dm.scene import Scene
from game.dm.words import WEARABLES
from game.state.model import Game

UNDRESS = WEARABLES | frozenset(
    """
    ring earring bracelet ribbon dress gown shirt chemise corset bodice stocking skirt blouse petticoat nightgown
    nightdress shift veil collar garter breeches trousers lace
    """.split()
)
BED = frozenset("bed pillow blanket sheet quilt mattress bedsheet bedroll coverlet bolster canopy".split())


def for_things(scene: Scene, game: Game) -> Scene:
    if not game.interlude:
        return scene
    return replace(scene, things=scene.things - UNDRESS - BED)
