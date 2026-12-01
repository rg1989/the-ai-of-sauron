"""The BOARD's "not here any more" part: who the act placed in this zone and who is gone from it, and how.

A caught creature burst into pages that flew home to the companion (a slain one fell and faded, one at rest faded in a
pale light: game/rules/defeat.py): it never stands, speaks or acts again. A creature that ran to another zone (a flee)
is there now, not caught. Play-1 showed the DM forgetting both.
"""

from game.content.model import Content
from game.rules import defeat
from game.state.model import Game

HEAD = "NOT HERE ANY MORE (never tell them as here, never have them speak or act):"


def gone_lines(game: Game, content: Content) -> list[str]:
    companion = content.act.people.get(content.act.companion)
    home = companion.name if companion else "the book"
    lines = []
    owns = defeat.own_words(content)
    for fig in game.figures.values():
        if fig.side == "hero":
            continue
        if defeat.gone(fig):
            words = defeat.said(fig.status, defeat.own_of(owns, fig.id, fig.status))
            lines.append(f"- {fig.name} ({fig.id}): {words['board'].format(home=home)}")
        elif fig.status == "here" and fig.zone != game.zone and _placed_here(fig.id, game, content):
            zone = content.zones.get(fig.zone)
            where = zone.name if zone else fig.zone
            lines.append(f"- {fig.name} ({fig.id}): {_went(game, fig.id)} {where}; not {_not(game, fig.id)}.")
    return [HEAD, *lines] if lines else []


def _went(game: Game, fid: str) -> str:
    """A person the story moved (game/rules/story_moves.py) went there; anyone else ran off."""
    return "went to" if _story_moved(game, fid) else "ran off to"


def _not(game: Game, fid: str) -> str:
    return "here" if _story_moved(game, fid) else "caught"


def _story_moved(game: Game, fid: str) -> bool:
    return any(key.split(":")[0] == fid for key in game.moved)


def _placed_here(fid: str, game: Game, content: Content) -> bool:
    person = content.act.people.get(fid)
    return person is not None and person.zone == game.zone
