"""Lint rules about things (narrator lines): a thing put in a figure's hands or on its body must be in its holds,
wears or looks; a thing said to lie, sit or stand here must be a ground item or part of the zone's scenery.
"""

from game.dm.scene import Scene
from game.dm.words import (
    ACQUIRE_VERBS,
    ADJECTIVE_ENDS,
    ADJECTIVES,
    BODY,
    DEFINITE,
    GROUND_PHRASES,
    HAS,
    HOLD_VERBS,
    HOLD_WINDOW,
    IN_WORDS,
    LETTING_GO,
    ON_WORDS,
    OWNED_ADJECTIVES,
    PHRASAL_OWN,
    PHRASAL_OWN_PARTS,
    PHRASAL_TAKE,
    PHRASAL_TAKE_PARTS,
    POSSESSIVE,
    REST_VERBS,
    REST_WINDOW,
    WEARABLES,
    WINDOW_STOPS,
    WITH_WINDOW,
    bare,
    is_possessive,
    singular,
)
from game.state.model import Figure

HOLD, TAKE, WEAR_IN = "hold", "take", "wear in"  # how the words put a thing on a figure
KEY_NOUNS = frozenset(
    "step steps part parts detail details point points reason reasons clue clues moment moments "
    "piece pieces role roles word words element elements factor factors question questions".split()
)


def _is_idiom(low: list[str], thing: str, at: int) -> bool:
    """Common non-object idioms using thing words ("key step", "ring to it")."""
    if thing == "key" and at + 1 < len(low) and low[at + 1] in KEY_NOUNS:
        return True
    return thing == "ring" and low[at + 1 : at + 3] == ["to", "it"]


def held_problems(clause: list[str], scene: Scene) -> list[str]:
    """A thing put in a figure's hands or on its body must be in its holds, wears or looks."""
    low = [w.lower() for w in clause]
    problems = []
    for at, word in enumerate(clause):
        owner = scene.figure_named(bare(word)) if is_possessive(word) else None
        if owner is not None:
            start, end = owned_span(low, at)  # "Nib's sunglasses": that figure's, exactly
            found = [f for f in scene.things_in(clause, start, end) if not _is_idiom(low, f[1], f[2])]
            problems += _owner_problems([owner], found, scene)
            continue
        window = hold_window(low, at)
        if window is None:
            continue
        start, end, how = window
        found = [
            f
            for f in scene.things_in(clause, start, end)
            if not _is_idiom(low, f[1], f[2]) and _counts(f, how, low, scene)
        ]
        problems += _owner_problems(scene.owners_before(clause, at), found, scene)
    return problems


def hold_window(low: list[str], at: int) -> tuple[int, int, str] | None:
    """Where the words at `at` put a thing on a figure: the span of words that may name it, and how."""
    word = low[at]
    after = low[at + 1] if at + 1 < len(low) else ""
    if word in HOLD_VERBS:
        return at + 1, _stop(low, at + 1, at + 1 + HOLD_WINDOW), HOLD  # "brandishes a fork", "draws a dagger"
    if word in ACQUIRE_VERBS or (word in PHRASAL_TAKE and after in PHRASAL_TAKE_PARTS):
        return at + 1, _stop(low, at + 1, at + 2 + HOLD_WINDOW), TAKE  # "grabs a broom", "picks up a key"
    if word in PHRASAL_OWN and after in PHRASAL_OWN_PARTS:
        return at + 2, _stop(low, at + 2, at + 2 + HOLD_WINDOW), HOLD  # "pulls out a sword", "puts on a hat"
    if word == "with" or word in HAS:
        return at + 1, _stop(low, at + 1, at + 1 + WITH_WINDOW), HOLD  # "with a pie", "has sunglasses"
    return _in_or_possessive(low, at)


def _in_or_possessive(low: list[str], at: int) -> tuple[int, int, str] | None:
    word = low[at]
    after = low[at + 1] if at + 1 < len(low) else ""
    on_body = at + 2 < len(low) and after in POSSESSIVE and low[at + 2] in BODY
    if word in ("in", "under") and on_body:
        return max(0, at - 4), at, HOLD  # "a pie under each arm"
    if word == "in" and after in IN_WORDS:
        return at + 1, at + 2 + OWNED_ADJECTIVES + 1, WEAR_IN  # "in a paper crown"
    let_go = bool(LETTING_GO & set(low[:at]))
    sits_on = at > 0 and low[at - 1] in ON_WORDS
    if word in POSSESSIVE and not let_go and not sits_on:
        start, end = owned_span(low, at)
        return start, end, HOLD  # "his sunglasses"
    return None


def _counts(found: tuple[str, str, int], how: str, low: list[str], scene: Scene) -> bool:
    """Whether a thing named in a window is put on the figure (and so must be theirs)."""
    _, thing, at = found
    if how == WEAR_IN and thing not in WEARABLES:
        return False  # "hides in a barrel"
    if at > 0 and low[at - 1] in DEFINITE and scene.on_ground(thing) and not scene.lies_here(thing):
        return False  # "hugs the crate": the crate standing here
    if how == TAKE and (scene.anyone_has(thing) or scene.lies_here(thing)):
        return False  # the give or pick_up step moves it
    return True


def owned_span(low: list[str], at: int) -> tuple[int, int]:
    """After an owner ("Nib's", "his"): the next word, past up to OWNED_ADJECTIVES adjectives ("his little red hat")."""
    end = at + 1
    while end < len(low) and end - at <= OWNED_ADJECTIVES and _is_adjective(low[end]):
        end += 1
    return at + 1, end + 1


def _is_adjective(word: str) -> bool:
    return word in ADJECTIVES or word.endswith(ADJECTIVE_ENDS)


def _stop(low: list[str], start: int, end: int) -> int:
    """The window ends at a word that aims instead of holds ("swings at the pie")."""
    for i in range(start, min(end, len(low))):
        if low[i] in WINDOW_STOPS:
            return i
    return end


def _owner_problems(owners: list[Figure], found: list[tuple[str, str, int]], scene: Scene) -> list[str]:
    """Fine when any figure named before has the thing ("Roman whacks Nib with his staff"); else the subject's."""
    problems = []
    for written, thing, _ in found:
        if owners and not any(scene.has(fig, thing) for fig in owners):
            problems.append(f"{owners[0].name} does not have {_a(written)}: tell only what the BOARD says they show.")
        if not owners and not scene.anyone_has(thing):
            problems.append(f"Nobody here has {_a(written)}: tell only what the BOARD shows.")
    return problems


def _a(word: str) -> str:
    return word if word.endswith("s") else f"a {word}"


def ground_problems(chunk: list[str], scene: Scene) -> list[str]:
    """A thing said to lie, sit or stand here must be a ground item or part of the zone's scenery."""
    low = [w.lower() for w in chunk]
    problems = []
    for written, thing, at in scene.things_at(chunk):
        if _is_idiom(low, thing, at) or _held_before(low, at) or scene.on_ground(thing):
            continue
        rests = any(w in REST_VERBS for w in low[at + 1 : at + 1 + REST_WINDOW])
        if rests or _ground_phrase(low, at):
            problems.append(f"No {singular(written)} lies here: only the ground items on the BOARD lie around.")
    return problems


def _held_before(low: list[str], at: int) -> bool:
    """Held, not lying: a hold verb or "with" just before, or an owner ("his", "Roman's") right before."""
    before = low[max(0, at - HOLD_WINDOW) : at]
    near = low[max(0, at - 1 - OWNED_ADJECTIVES) : at]
    owned = bool(POSSESSIVE & set(near)) or any(is_possessive(w) for w in near)
    return bool(HOLD_VERBS & set(before)) or "with" in before or owned


def _ground_phrase(low: list[str], at: int) -> bool:
    after = low[at + 1 : at + 7]
    return any(tuple(after[i : i + len(p)]) == p for p in GROUND_PHRASES for i in range(len(after)))
