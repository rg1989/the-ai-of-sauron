"""Initiative, a Dexterity check (SRD 5.2.1): d20 + the figure's initiative bonus.

    roll(game, content, fig, rng, notes=None, surprised=False) -> total

A hero's Luck (halfling) rolls a 1 again; armour it is not trained in gives disadvantage (a Dexterity d20 test); a
surprised figure rolls with disadvantage (SRD 5.2.1; the opening blow from an unnoticed square: game/rules/opening.py).
What changed the roll is said in `notes` (the fight's first turn cue shows them: game/table/stagehand.py).
"""

from game.content.model import Content
from game.rules import riders
from game.rules.dice import d20_lucky
from game.rules.sheets import untrained_armour
from game.state.model import Figure, Game


def roll(game: Game, content: Content, fig: Figure, rng, notes: list | None = None, surprised: bool = False) -> int:
    lucky = fig.side == "hero" and riders.lucky(game, content, fig)
    untrained = fig.side == "hero" and untrained_armour(game, content, fig)
    kept, _, again = d20_lucky(rng, dis=untrained or surprised, lucky=lucky)
    said = [f"{fig.name}: surprised, initiative with disadvantage"] if surprised else []
    if untrained:
        worn = content.items.get(fig.wears["body"].item, {}).get("name", fig.wears["body"].item)
        said.append(f"{fig.name}: initiative with disadvantage (untrained in the {worn})")
    if again:
        said.append(f"{fig.name}: Luck: a 1 for initiative, rolled again")
    if notes is not None:
        notes += said
    return kept + fig.init
