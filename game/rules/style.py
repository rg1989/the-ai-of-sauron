"""The DM's style sliders (owner, 2026-11-23: "add some sliders so I could adjust how my DM would behave ... during
the game as well through the settings"): eight table settings of five steps (game/rules/style_words.py) the host
moves in the lobby and in Settings > Game (game/table/style_command.py). The DM is told them as the system prompt's
DM STYLE part, which wins over the act's tone, role, VOICE and house rules where they differ; FLOOR never moves.

A game keeps only the host's choices (Game.style). A slider it does not name is at the act's `style` step, else the
slider's default (an act rated for adults starts its adult slider at Veiled, as its scenes did). The adult slider
tops at Romance unless the act is rated for adults; there its steps Veiled and Explicit are the scenes level the
mature block reads (heat), and an older save's explicit scenes read as Explicit. Permissiveness also moves the
patience judge's score: off at its top, one lower a step below, one higher for any fooling at its bottom.

    SLIDERS, slider(id), known(id), FLOOR
    top(content, id) -> 2 | 4
    level_of(game | None, content, id) -> 0..top
    choose(game, content, id, level)              the host's step
    heat(game | None, content) -> "veiled" | "explicit"
    block(game, content) -> {"sliders": [{id, name, level, top, steps}]} | None (the menu)
    prompt_part(game | None, content) -> str     the system prompt's DM STYLE part
    turn_part(game, content) -> str              the same as an order for this reply, in every turn prompt
    judged(game, content, score) -> score;  patience_off(game, content) -> bool
    felt(game, content, feels) -> feels    how a person is told to feel about the party after Evil
"""

from game.content.mature import is_mature
from game.content.model import Content
from game.rules.style_words import SLIDERS, Slider
from game.state.model import Game

HEAD = (
    "DM STYLE (the host's settings for this table; where they differ from the tone, the role, VOICE or a house rule, "
    "they win):"
)
TURN_HEAD = (
    "STYLE FOR THIS REPLY (the host's sliders, an order: they beat the tone, the role, VOICE, the house rules and "
    "each person's own manner and will; every step of this reply follows them):"
)
FLOOR = "- At every setting: every character is an adult, there is no sexual violence, and the absolute rules hold."
ROMANCE = 2  # the adult slider's top in an act not rated for adults
VEILED = 3
EXPLICIT = 4


def slider(sid: str) -> Slider:
    return next(s for s in SLIDERS if s.id == sid)


def known(sid: str) -> bool:
    return any(s.id == sid for s in SLIDERS)


def top(content: Content, sid: str) -> int:
    return ROMANCE if sid == "adult" and not is_mature(content) else 4


def level_of(game: Game | None, content: Content, sid: str) -> int:
    chosen = game.style if game is not None else {}
    if sid in chosen:
        return min(chosen[sid], top(content, sid))
    if sid == "adult" and is_mature(content) and game is not None and game.heat == "explicit":
        return EXPLICIT
    own = (content.act.style or {}).get(sid)
    if own is None and sid == "adult" and is_mature(content):
        own = VEILED
    return min(own if isinstance(own, int) else slider(sid).default, top(content, sid))


def choose(game: Game, content: Content, sid: str, level: int) -> None:
    game.style[sid] = level
    if sid == "adult" and is_mature(content):
        game.heat = heat(game, content)


def heat(game: Game | None, content: Content) -> str:
    return "explicit" if level_of(game, content, "adult") == EXPLICIT else "veiled"


def block(game: Game, content: Content) -> dict | None:
    if game.phase == "menu":
        return None
    sliders = []
    for s in SLIDERS:
        most = top(content, s.id)
        sliders.append(
            {
                "id": s.id,
                "name": s.name,
                "level": level_of(game, content, s.id),
                "top": most,
                "steps": [*s.steps[: most + 1]],
            }
        )
    return {"sliders": sliders}


def _lines(game: Game | None, content: Content) -> list[str]:
    return [
        f"- {s.name} ({s.steps[level_of(game, content, s.id)]}): {s.says[level_of(game, content, s.id)]}"
        for s in SLIDERS
    ]


def prompt_part(game: Game | None, content: Content) -> str:
    return "\n".join([HEAD, *_lines(game, content), FLOOR])


def turn_part(game: Game, content: Content) -> str:
    """The sliders again, last in the turn prompt, as an order (on live GLM the system part alone lost to the act's
    tone, as the mature scenes once did: docs/notes/loose-ends.md piece 3)."""
    return "\n".join([TURN_HEAD, *_lines(game, content), FLOOR])


FEEL_SHIFT = {0: 1, 4: -2}  # Evil step -> steps people are told to feel warmer (+) or colder (-); others: none


def felt(game: Game, content: Content, feels: int | None) -> int | None:
    """How a person is told to feel about the party after Evil (on live GLM, Cruel from words alone kept people mild;
    the BOARD's feelings it follows): Kind one step warmer, Cruel two colder; no view yet counts as neutral."""
    shift = FEEL_SHIFT.get(level_of(game, content, "evil"), 0)
    if not shift:
        return feels
    return min(4, max(0, (2 if feels is None else feels) + shift))


def patience_off(game: Game, content: Content) -> bool:
    return level_of(game, content, "permissive") == 4


def judged(game: Game, content: Content, score: int) -> int:
    """The judge's score after Permissiveness: 0 at Anything goes, one lower at Loose, one higher at Strict."""
    permissive = level_of(game, content, "permissive")
    if permissive == 4:
        return 0
    if permissive == 3:
        return max(0, score - 1)
    if permissive == 0 and score >= 1:
        return min(3, score + 1)
    return score
