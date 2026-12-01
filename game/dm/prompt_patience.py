"""The turn prompt's PATIENCE part (docs/notes/patience-design.md section 4): how the DM reacts to a player who fools
around, said to the DM for the hero whose player just spoke.

    turn_part(game, content, hero) -> str     "" when there is nothing to tell
    parts(game, content, said) -> [str]       the part as the turn prompt's list of parts (said: (hero, words) | None)

`Game.judged` ({"hero", "score", "mishap"}: game/table/patience_step.py) holds the line being answered. The part is
told only when that line is the speaking hero's and its player is not calm, or the line scored above 0, or a mishap
landed: with every count at 0 the turn prompt is the same bytes as before this work. It says the player's mood,
how the line was judged, how to react at that mood (the engine's RULES, which the act cannot take out, then the
act's own words for that mood from its `patience` setting), and a mishap when one landed: a fact already done
(FACTS), told as its kind is (TELLS: a cooling in the people's faces with no injury; a jinx as a bit of bad luck
with no injury; a hurt as a ridiculous accident) with only what the BOARD shows (BOARD), and for a jinx or a hurt
the act's accidents (`patience.mishaps`) or the engine's (DEFAULT_MISHAPS) as examples. Never a number of points.
"""

from game.content.model import Content
from game.rules import patience, sight
from game.rules.board import standing
from game.state.model import Game

HEAD = "PATIENCE with {name}'s player: {mood}."
MOOD_WORDS = {
    "calm": "calm",
    "amused": "you are amused",
    "irritated": "you are irritated",
    "angry": "you are angry",
    "fed_up": "you are fed up",
}
VERDICTS = (
    "Their line plays the story",
    "Their line is a harmless joke or a silly aside",
    "Their line is absurd, crude or pointless for this scene",
    "Their line tries to break the game or drag the story somewhere else",
)
EASING = (
    "Answer it fairly and fully, as you would any good line; your mood with this player is easing: let it show only "
    "in a touch of tone, never in what happens."
)
# Owner, 2026-11-22: a silly act was answered "no, it does not happen". The hero does what the player says; the
# world answers it, worse the more patience is gone. Never a flat refusal.
LET_IT_HAPPEN = (
    "The hero does what the player said, with their own body, what they hold and what the BOARD shows: tell it "
    "happening. Never answer that it does not happen, and never say the line is wrong or not how the game is played. "
    "If something it needs is not on the BOARD, the hero reaches for it and finds nothing, and looks a fool."
)
RULES = {
    "amused": (
        "Laugh it off: one short, funny remark in your own voice about the silliness; the people here react lightly "
        "(a smile, a snort, a raised brow). It goes a little wrong, or simply nowhere; then the story goes on."
    ),
    "irritated": (
        "Let it be heard: be plainly dry and short. No laugh, no praise. One pointed remark that the joke has worn "
        "thin. It backfires: the hero looks foolish, the people here roll their eyes or go cool, and the story "
        "comes back to the scene."
    ),
    "angry": (
        "Say it openly, in the story's own voice: warn this player plainly that the world's patience is ending and "
        "that more nonsense will soon cost their hero. Speak as the story, never as the game or the table. Cold and "
        "clipped. It backfires badly in the scene: the people here turn cold or turn away, and it gains the hero "
        "nothing."
    ),
    "fed_up": (
        "You have had enough: one cold, final line, no remark on the joke. The world itself answers it: it goes "
        "wrong for the hero at once, and the people here ignore them."
    ),
}
ALONE_RULES = {
    "amused": (
        "Nobody is here to see or hear this. Answer as the narrator only: one short, dry remark in the story's voice "
        "noting that nobody was looking and the act impressed no one, then go on with the story. Never invent a "
        "witness."
    ),
    "irritated": (
        "Nobody is here to see or hear this. Answer as the narrator only: dry and short, noting plainly that the "
        "empty surroundings did not care and the stunt achieved nothing; bring the story back. Never invent a witness."
    ),
    "angry": (
        "Nobody is here to see or hear this. Answer as the narrator only, cold and clipped: warn this player plainly "
        "in the story's voice that the world's patience is ending and more nonsense will soon cost their hero. "
        "It happens, gains nothing and goes a little wrong; never invent a witness."
    ),
    "fed_up": (
        "Nobody is here to see or hear this. Answer as the narrator only: one cold, final line; it happens, nobody "
        "saw it, and it goes wrong for the hero at once."
    ),
}
VOICE = "How you sound now: {words}"
FACTS = {
    "cold": (
        "the people here have taken against the party for {hero}'s nonsense: they think less of the heroes now. Let "
        "the silly act have its real, unwelcome result in the scene"
    ),
    "jinx": "bad luck now dogs {hero}: their next few tries will go badly",
    "hurt": "{hero} is hurt a little: a real but small injury, already counted",
}
MISHAP = "MISHAP (the game has already done it; tell it as what comes of the hero's act): {fact}."
# How each kind is told (play 1 of The Invitation: a cooling told as a wax burn said more than the state did)
TELLS = {
    "cold": (
        "Tell it in the people's faces and words, as the scene's own unwelcome answer to the silly act, in character "
        "and in your own voice. It is no accident and no injury: nobody is hurt."
    ),
    "jinx": (
        "Tell it as a small, ridiculous bit of bad luck that starts now, in character and in your own voice. It is "
        "no injury: nobody is hurt."
    ),
    "hurt": "Tell it as a ridiculous accident of this story that hurts a little, in character and in your own voice.",
}
BOARD = (
    "Use only what the BOARD shows: no new person, creature or thing. Never say a number, and never speak of the "
    "game's judging, moods or penalties."
)
EXAMPLES = "Accidents that fit this story: {examples}."
DEFAULT_MISHAPS = (
    "a twisted ankle on a loose stone; a bootlace that comes undone at the worst moment; a sleeve caught on "
    "something the BOARD shows; a sneeze that will not stop; a bump on the head from something the BOARD shows"
)


def turn_part(game: Game, content: Content, hero: str | None) -> str:
    judged = game.judged
    if not judged or hero is None or judged.get("hero") != hero or hero not in game.figures:
        return ""
    mood = patience.mood_of(game, hero)
    score = int(judged.get("score") or 0)
    mishap = judged.get("mishap")
    if mood == patience.CALM and score == 0 and not mishap:
        return ""
    name = game.figures[hero].name
    told = "fed_up" if mishap else (mood if mood != patience.CALM else "amused")
    lines = [HEAD.format(name=name, mood=MOOD_WORDS[told]), VERDICTS[score] + "."]
    alone = not _anyone_watching(game, content)
    lines += _mishap(content, name, mishap) if mishap else _reaction(content, told, score, alone=alone)
    return "\n".join(lines)


def _anyone_watching(game: Game, content: Content) -> bool:
    shown = sight.in_sight(game, content)
    return any(f.side != "hero" and standing(f) and f.id in shown for f in game.here())


def _reaction(content: Content, mood: str, score: int, *, alone: bool = False) -> list[str]:
    if score == 0:
        return [EASING]
    lines = [LET_IT_HAPPEN, (ALONE_RULES if alone else RULES)[mood]]
    words = _words(content).get(mood)
    if isinstance(words, str) and words.strip():
        lines.append(VOICE.format(words=words.strip()))
    return lines


def _mishap(content: Content, name: str, kind: str) -> list[str]:
    lines = [MISHAP.format(fact=FACTS[kind].format(hero=name)), LET_IT_HAPPEN, TELLS[kind], BOARD]
    words = _words(content).get("fed_up")
    if isinstance(words, str) and words.strip():
        lines.append(VOICE.format(words=words.strip()))
    if kind == "cold":
        return lines  # told in the people, not as an accident
    own = _words(content).get("mishaps")
    examples = "; ".join(own) if isinstance(own, list) and own else DEFAULT_MISHAPS
    lines.append(EXAMPLES.format(examples=examples))
    return lines


def _words(content: Content) -> dict:
    return content.act.patience or {}


def parts(game: Game, content: Content, said: tuple[str, str] | None) -> list[str]:
    text = turn_part(game, content, said[0] if said else None)
    return [text] if text else []
