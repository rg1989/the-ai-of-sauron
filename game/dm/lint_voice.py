"""A figure that has no words is given none (final play of The Invitation: the dead and the wolves spoke whole
sentences, and `talks: false` only decides who speaks first). A person's `voice_of`, else its kind's
(content/catalog/kinds.json), is "none" (a beast: it has no say at all; the narrator tells its sounds) or "few" (one
of the dead: a say of at most FEW words, as Henrik's "Tomas... Tomas..."). "" or nothing: any say.

    voice_of(content, fig) -> "none" | "few" | ""
    voice_problems(by, text, game, content) -> [problem]
"""

import re

from game.content.model import Content
from game.state.model import Game

FEW = 4
WORDS = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)?")


def voice_of(content: Content, fig) -> str:
    person = content.act.people.get(fig.id)
    own = getattr(person, "voice_of", "") if person is not None else ""
    return own or (content.kinds.get(fig.kind) or {}).get("voice_of", "")


def voice_problems(by: str, text: str, game: Game, content: Content) -> list[str]:
    fig = game.figures.get(by) if by != "narrator" else None
    if fig is None or fig.side == "hero":
        return []
    voice = voice_of(content, fig)
    if voice == "none":
        return [
            f"{fig.name} has no words: give {fig.name} no say at all; the narrator tells the sounds {fig.name} makes."
        ]
    if voice == "few" and len(WORDS.findall(text)) > FEW:
        return [
            f"{fig.name} has only a few words: a say by {fig.name} is four words at most (as 'Tomas... Tomas...'); "
            "the narrator tells the rest."
        ]
    return []
