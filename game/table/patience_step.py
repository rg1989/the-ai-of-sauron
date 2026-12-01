"""The DM's patience around one answer to a player's own words (docs/notes/patience-design.md): what
game/table/jobs.py `player_says` does before and after the DM answers a line that was not a plain walk or pass.

    before_answer(work, hero, text)   judge the line, count it, land a mishap when one is due, tell the DM
    after_answer(work)                the judged line is answered: nothing more to tell

The judge (game/table/patience_judge.py) scores the line 0..3; the count of that hero's player moves
(game/rules/patience.py counted); a mishap lands (game/table/mishaps.py) when the player was fed up before this line
and the line scored MISHAP_SCORE or more, and then the count drops by MISHAP_DROP. A change of mood is the quiet
state beat `mood` (`hero`, `mood`). `Game.judged` ({"hero", "score", "mishap"}) tells the DM's turn prompt
(game/dm/prompt_patience.py) while it answers, and is None when there is nothing to tell (a calm player's good line),
so its prompt is the same as before. Only the hero whose player spoke is touched. With no decider every line is 0
and a calm table stays calm.
"""

from game.rules import patience, style
from game.table import mishaps, patience_judge


def before_answer(work, hero: str, text: str, *, score: int | None = None) -> None:
    stage = work.stage
    game = stage.game
    before = game.patience.get(hero, 0)
    if style.patience_off(game, stage.content):  # Permissiveness at Anything goes: no judge, the player is calm
        _count(stage, hero, before, 0)
        game.judged = None
        return
    if score is None:
        score = patience_judge.score(stage, hero, text)
    score = style.judged(game, stage.content, score)
    after = patience.counted(before, score)
    mishap = mishaps.land(stage, hero) if patience.mishap_due(before, score) else None
    if mishap:
        after = max(0, after - patience.MISHAP_DROP)
    _count(stage, hero, before, after)
    told = score > 0 or mishap is not None or patience.mood(after) != patience.CALM
    game.judged = {"hero": hero, "score": score, "mishap": mishap} if told else None


def after_answer(work) -> None:
    work.stage.game.judged = None


def _count(stage, hero: str, before: int, after: int) -> None:
    counts = stage.game.patience
    if after:
        counts[hero] = after
    else:
        counts.pop(hero, None)
    mood = patience.mood(after)
    if mood != patience.mood(before):
        stage.record("state", what="mood", hero=hero, mood=mood)
