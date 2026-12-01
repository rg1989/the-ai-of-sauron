"""A jinx: a mishap of the DM's patience (game/table/mishaps.py) makes a hero's next d20 rolls (attacks, checks and
saves) at a disadvantage. `Game.jinxed` keeps the rolls each hero has left (game/rules/patience.py JINX_ROLLS).

    edge(game, fig) -> NOTE | None     the roll is at a disadvantage, said in its notes
    spend(game, fig)                   the roll was made: one roll fewer, none left forgets it
"""

from game.state.model import Figure, Game

NOTE = "Bad luck: disadvantage (a mishap)"


def edge(game: Game, fig: Figure) -> str | None:
    return NOTE if game.jinxed.get(fig.id, 0) > 0 else None


def spend(game: Game, fig: Figure) -> None:
    left = game.jinxed.get(fig.id, 0)
    if left > 1:
        game.jinxed[fig.id] = left - 1
    elif left:
        del game.jinxed[fig.id]
