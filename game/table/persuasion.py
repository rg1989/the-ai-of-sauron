"""How convincing the player's words were (docs/decisions.md section 6), for a persuasion, deception or
intimidation check the DM asks for while it answers them.

    convincing(stage, fig, key, why) -> bool     True: a strong argument, advantage on the roll

Only while a DM answer to a player's words runs (`stage.said` is (hero, words): game/table/director.py Work.answer)
and only for the hero who spoke: one `clef` score ask, weak, fair or strong; a score of STRONG or more is a
convincing argument. No decider, a failed ask, another skill or another hero: False, the roll as before. A weak
argument is never punished.
"""

import logging

log = logging.getLogger("game.table.persuasion")

SKILLS = ("persuasion", "deception", "intimidation")
CRITERIA = ["weak", "fair", "strong"]
STRONG = 1.5
NOTE = "a convincing argument"
CONTEXT_LINES = 4  # the last lines of the log the model reads
# measured on clef (2026-11-18): without it a clear, fitting argument scored 1.45; with it 1.86, a bare demand 0.03
FRAME = (
    "A game master judges a hero's argument in a friendly storybook game, as a fair game master would: a clear "
    "reason that speaks to what the listener cares about is strong; a bare demand is weak."
)


def convincing(stage, fig, key: str, why: str) -> bool:
    said = stage.said
    if key not in SKILLS or stage.decider is None or not said or said[0] != fig.id:
        return False
    question = {
        "type": "score",
        "instructions": f"How convincing is what {fig.name} said, for this: {why or key}?",
        "criteria": CRITERIA,
    }
    answers = stage.decider.ask("clef", _state(stage, fig, said[1]), {"convincing": question})
    score = _score(answers)
    log.info("convincing %s (%s): %.2f", fig.name, key, score)
    return score >= STRONG


def _state(stage, fig, words: str) -> str:
    recent = stage.game.log[-CONTEXT_LINES:]
    lines = [f"{line.name}: {line.text}" for line in recent if line.text != words]
    parts = [FRAME]
    if lines:
        parts.append("What was said just before:\n" + "\n".join(lines))
    parts.append(f'{fig.name} said: "{words}"')
    return "\n\n".join(parts)


def _score(answers) -> float:
    answer = answers.get("convincing") if isinstance(answers, dict) else None
    try:
        return float(answer["score"])
    except (TypeError, KeyError, ValueError):
        return 0.0
