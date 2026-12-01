"""Lint rules about living things (narrator lines; play-1, acceptance item 1):

- a creature that is not a catalogue kind ("a very indignant bee") must be shown by a figure here (its name, kind or
  looks), unless the words deny it or compare ("no bee", "like a bee");
- people in a crowd ("the villagers wave and cheer", "heads peek from round doors") said to act here must stand here;
- a known figure that ran to another zone is not here by its body either ("Gorp's ears perk up");
- a creature caught in this zone (its pages flew home) only bursts: it never leads, waits or speaks on; a slain one
  or one at rest (a slay act, game/rules/defeat.py) only falls, dies or fades.
"""

from game.dm.scene import Scene
from game.dm.words import bare, is_possessive, singular
from game.dm.words_living import (
    ARTICLES_AND_DETS,
    BAT_AFTER,
    BURSTING,
    CREATURE_VERBS,
    CREATURES,
    CROWD_ACTS,
    DISH_OF_BEFORE,
    DUCK_AFTER,
    FACES,
    FISH_AFTER,
    LEADING,
    NON_LIVING_BEFORE,
    NOT_HERE_BEFORE,
    OWN_BODY,
    PEEKING,
    PEOPLE,
    PRODUCT_AFTER,
    VERB_BEFORE,
)
from game.dm.words_who import ACTING, MOTION_WINDOW
from game.rules import defeat

CAUGHT_ACTING = (ACTING | LEADING) - BURSTING
ENDED_ACTING = (ACTING | LEADING) - defeat.ENDING  # what a slain or rested creature can no longer do


def living_problems(chunk: list[str], scene: Scene) -> list[str]:
    low = [bare(w).lower() for w in chunk]
    problems = []
    for at, word in enumerate(low):
        if word in CREATURES or singular(word) in CREATURES:
            problems += _creature(chunk, low, at, scene)
        elif word in PEOPLE or singular(word) in PEOPLE:
            problems += _crowd(low, at, scene, CROWD_ACTS | ACTING)
        elif word in FACES:
            problems += _crowd(low, at, scene, PEEKING)
    return problems


def gone_problems(chunk: list[str], scene: Scene) -> list[str]:
    """Someone known who is not here, by a body part; someone caught here, acting on."""
    problems = []
    for at, word in enumerate(chunk):
        if not word[:1].isupper():
            continue
        name = bare(word)
        nxt = chunk[at + 1] if at + 1 < len(chunk) else ""
        after = [w.lower() for w in chunk[at + 1 : at + 1 + MOTION_WINDOW]]
        absent = scene.absent_name(name)
        if absent and is_possessive(word, nxt) and after[:1] and after[0] in OWN_BODY:
            problems.append(f"{absent} is not here: speak of them as elsewhere, or leave them out.")
        caught = scene.caught_name(name)
        status = scene.gone_as.get(caught or "", "caught")
        acting = CAUGHT_ACTING if status == "caught" else ENDED_ACTING
        if caught and not is_possessive(word, nxt) and any(w in acting for w in after):
            problems.append(defeat.said(status, scene.gone_own.get(caught, ""))["lint"].format(name=caught))
    return problems


def _creature(chunk: list[str], low: list[str], at: int, scene: Scene) -> list[str]:
    word = singular(low[at])
    if _denied(low, at) or _not_alive(chunk, low, at) or scene.shows_living(word):
        return []
    return [f"No {word} is on the BOARD: only the figures listed live here; spawn a kind, or leave it out."]


def _not_alive(chunk: list[str], low: list[str], at: int) -> bool:
    """Food, material, object modifier ("roast duck", "goat cheese", "spider web") or verb ("bats an eye", "ducks")."""
    before = low[at - 1] if at > 0 else ""
    after = low[at + 1] if at + 1 < len(low) else ""
    if before in NON_LIVING_BEFORE or after in PRODUCT_AFTER:
        return True
    if at >= 2 and before == "of" and low[at - 2] in DISH_OF_BEFORE:
        return True
    if low[at] in CREATURE_VERBS and before not in ARTICLES_AND_DETS:
        if before in VERB_BEFORE or (at > 0 and chunk[at - 1][:1].isupper()):
            return True
        ahead = set(low[at + 1 : at + 4])
        if low[at] in ("bat", "bats") and ahead & BAT_AFTER:
            return True
        if low[at] in ("duck", "ducks") and ahead & DUCK_AFTER:
            return True
        if low[at] in ("fish", "fishes") and ahead & FISH_AFTER:
            return True
    return False


def _crowd(low: list[str], at: int, scene: Scene, acts: frozenset) -> list[str]:
    if low[at] in ("people", "folk") and len(scene.here) > 1:
        return []
    after = low[at + 1 : at + 1 + MOTION_WINDOW]
    if not any(w in acts for w in after) or _denied(low, at) or scene.shows_living(singular(low[at])):
        return []
    return [f"No {low[at]} are on the BOARD: only the figures listed stand here; spawn someone, or leave them out."]


def _denied(low: list[str], at: int) -> bool:
    """ "no bee", "like a bee", "as a bee": not said to be here ("as heads peek" is a time, not a likeness)."""
    before = low[max(0, at - 3) : at]
    if NOT_HERE_BEFORE & set(before):
        return True
    return at >= 2 and low[at - 2] == "as" and low[at - 1] in ("a", "an")
