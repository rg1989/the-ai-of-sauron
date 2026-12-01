"""Cutting a reply at an act that is still refused after its repair (game/dm/turn.py).

cut_reply(raw, step, game) -> the reply with only the steps before `step` (numbered from 1), less the lines just
before it that tell of the act's own figures (as speaker or by name: "Nib bunches up to run." before Nib's refused
walk may tell it as done). None when no line is left: the answer is then a toast. Nothing after the act is kept:
those lines may tell the act as done.
"""

from game.dm.words import WORD
from game.state.model import Game


def cut_reply(raw: dict, step: int, game: Game) -> dict | None:
    items = raw.get("steps") if isinstance(raw, dict) else None
    if not isinstance(items, list) or step < 1 or step > len(items):
        return None
    names = _names_in(items[step - 1], game)
    kept = list(items[: step - 1])
    while kept and _tells_of(kept[-1], names):
        kept.pop()
    if not any(_has_words(item) for item in kept):
        return None
    return {**raw, "steps": kept}


def _has_words(item) -> bool:
    say = item.get("say") if isinstance(item, dict) else None
    return isinstance(say, dict) and isinstance(say.get("text"), str) and bool(say["text"].strip())


def _names_in(item, game: Game) -> set[str]:
    """Lower-case ids and name words of the figures the act names in its fields."""
    act = item.get("do") if isinstance(item, dict) else None
    found: set[str] = set()
    for value in (act or {}).values():
        fig = game.figures.get(value) if isinstance(value, str) else None
        if fig is not None:
            found.add(fig.id.lower())
            found |= {w.lower() for w in WORD.findall(fig.name)}
    return found


def _tells_of(item, names: set[str]) -> bool:
    say = item.get("say") if isinstance(item, dict) else None
    if not isinstance(say, dict):
        return False
    if str(say.get("by", "")).lower() in names:
        return True
    words = {w.lower().removesuffix("'s").removesuffix("’s") for w in WORD.findall(str(say.get("text", "")))}
    return bool(words & names)
