"""The end of a creature: beaten to 0 HP, befriended or tricked, it leaves the story as its act says
(game/rules/defeat.py).

Only a creature of the catalogue (its kind is in content.kinds) that is not on the party's side can be ended this way:
never a hero, the companion or a person. It drops everything it holds onto its square first (right hand, then left),
then its status becomes "caught" (an act whose defeat is catch: its kind's page is home, Game.pages, once per kind),
or "slain" (slay, beaten) or "rested" (slay, befriended or tricked: laid to rest); it leaves the snapshot from that
moment, its cue's beat.
"""

from game.content.model import Content
from game.rules import defeat
from game.rules.events import Events
from game.rules.items import HANDS, drop
from game.state.model import Figure, Game

PARTY = ("hero", "friend")


def catchable(content: Content, fig: Figure) -> bool:
    """A creature of the catalogue that is not on the party's side."""
    return fig.kind in content.kinds and fig.side not in PARTY


def catch(game: Game, content: Content, figure_id: str, on_event=None, how: str = "beat"):
    """End the creature (`how`: beat, befriend or trick). Returns the events in order: ("drop", ground id) for each
    held item, then (its new status, figure id), each told to `on_event` the moment it is made; or a reason, and
    nothing changed."""
    fig = game.figures.get(figure_id)
    if fig is None or fig.status != "here":
        name = fig.name if fig else figure_id
        return f"{name} is not here to catch."
    if not catchable(content, fig):
        return f"{fig.name} cannot be caught."
    told = Events(on_event)
    for hand in HANDS:
        if hand in fig.holds:
            told(("drop", drop(game, figure_id, hand).id))
    fig.status = defeat.status_of(defeat.mode(content), how)
    if fig.status == "caught" and fig.kind not in game.pages:
        game.pages.append(fig.kind)
    told((fig.status, figure_id))
    return told.list
