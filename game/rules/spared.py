"""May this figure be harmed? The one rule every blow, spell, shove, steal and fight asks (package G1, rule 1).

A person of the act may say `"spared": "<one sentence>"`: nobody can attack, shove, steal from or cast a harmful
spell at them, and they never join a fight's order. A refusal is the act's own sentence, which the player reads; the
DM is told the same as a fact in its board list ("cannot be harmed: <sentence>", game/dm/board_text.py). A spared
person keeps the side the story gives them (the lord is neutral), so their ring has that side's colour. Before this
rule the only gate was the side: nobody harms their own side, which stays the first refusal.

    sentence(content, figure) -> str                  the act's sentence; "" for anyone who may be harmed
    refusal(content, me, target) -> str | None        why `me` may not harm `target`: on its side, else spared
    fact(content, figure) -> str                      the DM's words: "cannot be harmed: <sentence>", or ""
"""

from game.content.model import Content
from game.rules.board import same_team
from game.state.model import Figure


def sentence(content: Content | None, figure: Figure) -> str:
    if content is None:
        return ""
    person = content.act.people.get(figure.id)
    line = getattr(person, "spared", "") if person is not None else ""
    return line.strip() if isinstance(line, str) else ""


def refusal(content: Content | None, me: Figure, target: Figure) -> str | None:
    if same_team(me, target):
        return f"{target.name} is on {me.name}'s side."
    return sentence(content, target) or None


def fact(content: Content, figure: Figure) -> str:
    line = sentence(content, figure)
    return f"cannot be harmed: {line}" if line else ""
