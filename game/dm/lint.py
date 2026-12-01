"""The narration lint: one say against the board (SPEC section 6, "How a reply is checked"). Pure and deterministic.

lint(say, game, content) -> problems, each a short sentence the brain can act on. turn.py lints each say against
the state after the steps before it (so a spawn or a give earlier in the reply counts). A player's own words are
never linted. The speaker and name rules check every say; the rules about who acts here, what figures hold, what
lies around and who stands near whom check narrator lines only (a figure may boast, lie or be wrong).

The rules live in lint_names.py (names), lint_here.py (who acts here), lint_things.py (held and lying things) and
lint_near.py (who stands near whom), lint_shown.py (captures and hurts the board does not show; lint_down.py: in a
fight nobody standing is told down; lint_dead.py: in a slay act nobody standing is told dead), lint_turns.py (in a
fight nobody calls turns), lint_adults.py (a mature act names no child), lint_voice.py (a figure with no words
says nothing; one of few words says four at most).
In an interlude of a mature act the held and lying rules let words of undress and of a bed
pass (lint_undress.py).
"""

from game.content.model import Content
from game.dm.lint_adults import adult_problems
from game.dm.lint_here import here_problems
from game.dm.lint_names import is_heading, name_problems
from game.dm.lint_near import near_problems
from game.dm.lint_shown import shown_problems
from game.dm.lint_things import ground_problems, held_problems
from game.dm.lint_turns import foe_question_problems, turn_problems
from game.dm.lint_undress import for_things
from game.dm.lint_voice import voice_problems
from game.dm.reply import Say
from game.dm.scene import scene_of
from game.dm.words import WORD, comma_chunks, pieces
from game.rules import sight
from game.state.model import Game


def lint(
    say: Say,
    game: Game,
    content: Content,
    spoken_by_player: str | None = None,
    hp_before: dict | None = None,
    fighting: bool | None = None,
) -> list[str]:
    """hp_before: figure id -> hp when the answer began (turn.py); a heal told needs a figure healed since.
    fighting: lint as in a fight (turn.py: a line before the reply's own fight or attack act); None: game.fight."""
    if spoken_by_player:
        return []  # a player's own words are theirs
    if fighting is None:
        fighting = game.fight is not None
    scene = scene_of(game, content)
    things = for_things(scene, game)  # in an interlude, undress and a bed are told (game/dm/lint_undress.py)
    problems = speaker_problems(say.by, game) + turn_problems(say.text, game) + sight_problems(say.by, game, content)
    problems += foe_question_problems(say.by, say.text, game)
    problems += voice_problems(say.by, say.text, game, content)  # no words, or a few (lint_voice.py)
    problems += adult_problems(say.text, content)  # a mature act has only adults (lint_adults.py)
    previous: list[str] = []
    for piece in pieces(say.text):
        clause = WORD.findall(piece)
        if not is_heading(clause, previous):
            problems += name_problems(clause, piece, scene)
        if say.by == "narrator":
            problems += here_problems(clause, piece, scene)
            problems += held_problems(clause, things)
            problems += near_problems(clause, scene)
            problems += shown_problems(piece, scene, hp_before, fighting=fighting)
            for chunk in comma_chunks(piece):
                problems += ground_problems(chunk, things)
        previous = clause
    return list(dict.fromkeys(problems))


def speaker_problems(by: str, game: Game) -> list[str]:
    """The speaker is the narrator or a figure standing in this zone, never a hero."""
    if by == "narrator":
        return []
    fig = game.figures.get(by)
    if fig is None:
        named = [f for f in game.here() if f.name.lower() == by.lower()]
        if named:
            return [f"'{by}' is a name: use the id {named[0].id}."]
        return [f"'{by}' is not on the BOARD: a say is by narrator or the id of a figure standing here."]
    if fig.side == "hero":
        return [f"{fig.name} is a hero: players speak for their heroes; tell what happens in a narrator line."]
    if fig.zone != game.zone or fig.status != "here":
        return [f"{fig.name} is not here: only a figure standing in this zone may speak."]
    return []


def sight_problems(by: str, game: Game, content: Content) -> list[str]:
    """A figure the party does not see speaks to nobody (game/rules/sight.py): a figure inside a shut building too."""
    fig = game.figures.get(by) if by != "narrator" else None
    if fig is None or fig.zone != game.zone or fig.status != "here" or fig.id in sight.in_sight(game, content):
        return []
    return [f"{fig.name} is out of sight: walk them into sight first."]
