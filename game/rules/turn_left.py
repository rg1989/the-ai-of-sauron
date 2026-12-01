"""Whether the current hero's turn has anything left (the turn ends by itself when it has not: game/table/jobs.py).

spent(game, content) -> bool        the action is used, no movement is left, no Nick extra attack is left, and no
                                    bonus action is left that the hero could use now to some end
bonus_ready(game, content, fig)     a bonus attack or feature it could still use now: the extra attack of a
                                    second Light weapon after a Light attack, Second Wind while hurt, Lay on Hands
                                    with a hurt friend beside it, Bardic Inspiration with a friend in range
                                    who holds no die (Steady Aim needs the movement unspent), a bonus-action
                                    spell that could still do something (game/rules/spell_left.py)
"""

from game.content.model import Content
from game.rules import features, moves, spell_left, turn_cost
from game.rules.armed import OFFHAND, attacks_of
from game.rules.board import same_team, standing
from game.rules.feature_use import INSPIRE_RANGE
from game.rules.grid import distance
from game.state.model import Attack, Figure, Game


def spent(game: Game, content: Content) -> bool:
    fight = game.fight
    if not (fight.action_used and fight.move_left <= 0):
        return False
    fig = game.figures[fight.current]
    if _free_ready(game, content, fig):
        return False
    return fight.bonus_used or not bonus_ready(game, content, fig)


def _free_ready(game: Game, content: Content, fig: Figure) -> bool:
    """A Nick offhand attack or a free feature (Action Surge) that can still be used on this turn."""
    sheet = game.sheets.get(fig.id) or content.heroes.get(fig.id) or {}
    for attack in attacks_of(fig, content):
        if not attack.free or turn_cost.refusal(game, content, fig, attack):
            continue
        if attack.id.endswith(OFFHAND):
            return True
        if attack.feature and features.left(content, sheet, attack.feature) > 0:
            return True
    return False


def bonus_ready(game: Game, content: Content, fig: Figure) -> bool:
    sheet = game.sheets.get(fig.id) or content.heroes.get(fig.id) or {}
    for attack in attacks_of(fig, content):
        if not attack.bonus or turn_cost.refusal(game, content, fig, attack):
            continue
        if attack.feature and features.left(content, sheet, attack.feature) == 0:
            continue
        if _to_some_end(game, content, fig, attack):
            return True
    return _bonus_move_ready(game, content, fig, sheet)


def _bonus_move_ready(game: Game, content: Content, fig: Figure, sheet: dict) -> bool:
    """A Cunning Action bonus move (Dash, Disengage, Hide) that is not refused."""
    for move in moves.offered(sheet):
        if not move.bonus or turn_cost.refusal(game, content, fig, moves.made(move)):
            continue
        if not moves._refusal(game, content, fig, move, fig):
            return True
    return False


def _friends(game: Game, fig: Figure, reach: int) -> list[Figure]:
    here = (f for f in game.figures.values() if f.zone == fig.zone and f.status == "here")
    return [f for f in here if (f.id == fig.id or same_team(f, fig)) and distance(f.cell, fig.cell) <= reach]


def _to_some_end(game: Game, content: Content, fig: Figure, attack: Attack) -> bool:
    if attack.spell:
        return spell_left.ready(game, content, fig, attack)
    if attack.feature == "second-wind":
        return fig.hp < fig.max_hp
    if attack.feature == "lay-on-hands":
        return any(f.hp < f.max_hp for f in _friends(game, fig, 1))
    if attack.feature == "bardic-inspiration":
        return any(f.id != fig.id and standing(f) and not f.inspired for f in _friends(game, fig, INSPIRE_RANGE))
    return attack.feature != "steady-aim"
