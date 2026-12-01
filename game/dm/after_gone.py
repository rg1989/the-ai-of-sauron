"""The steps of a reply that come after its own figure is gone (game/dm/turn.py attempt; docs/notes/last-look.md
piece 5): a say by a figure, or an act of a figure (its `who`), that an earlier step of the same reply ended (caught,
slain or rested). The board has already shown its end; its last words cannot be heard. Such a step is dropped and
logged, every other step is kept, and no repair round is spent on it (in the crypt an act of Lady Sabine's after
her catch cut the reply, and the quest step after it was lost). A figure gone before the reply began is not this
rule: its lines are refused and repaired as before.

    ended_now(before, game) -> {id}       the figures gone in `game` that were not gone in `before`
    gone_step(step, ended, game) -> id | None   the ended figure the step belongs to, or None
"""

from game.rules import defeat
from game.state.model import Game


def ended_now(before: Game, game: Game) -> set[str]:
    return {fid for fid, fig in game.figures.items() if defeat.gone(fig) and not _gone_in(before, fid)}


def gone_step(step, ended: set[str], game: Game) -> str | None:
    if not ended:
        return None
    by = getattr(step, "by", None)
    named = by if by is not None else (getattr(step, "fields", None) or {}).get("who")
    if not isinstance(named, str):
        return None
    if named in ended:
        return named
    match = [fid for fid in ended if game.figures[fid].name.lower() == named.lower()]
    return match[0] if match else None


def _gone_in(game: Game, fid: str) -> bool:
    fig = game.figures.get(fid)
    return fig is not None and defeat.gone(fig)
