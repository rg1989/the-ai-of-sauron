"""Friends who fight (docs/notes/crypt-fixes.md, piece 7). A figure that follows the party, is on the friend side
and has attacks of its own (Luca after join_party) is in a fight's order on the party's side: its turn is played by
code as a foe's is (game/rules/tactics.py: it goes for the foes of the fight), the DM never moves it out of turn
(game/dm/acts/base.py fighting_out_of_turn), the foes may go for it, at 0 HP it is down (game/rules/harm.py) and it
comes round when the fight ends, as a person does (game/rules/fight.py finish). The party is beaten when no hero
stands, whoever else does. The companion, a friend with no attacks and a person the act spares stay out, as
before.

    fights(game, content, fig) -> bool        this figure fights beside the party
    fighters(game, content) -> [Figure]       those on the party's zone who do
"""

from game.content.model import Content
from game.rules import spared
from game.rules.board import in_zone, standing
from game.state.model import Figure, Game


def fights(game: Game, content: Content, fig: Figure) -> bool:
    if fig.side != "friend" or fig.follows != "party" or not fig.attacks:
        return False
    if content is not None and fig.id == content.act.companion:
        return False
    if spared.sentence(content, fig):
        return False
    return standing(fig) and fig.zone == game.zone


def fighters(game: Game, content: Content) -> list[Figure]:
    return [f for f in in_zone(game, game.zone) if fights(game, content, f)]
