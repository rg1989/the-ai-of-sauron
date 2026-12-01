"""How people feel about the party (docs/decisions.md section 5): a figure's `feels`, None (no view yet) or 0..4.

    after_answer(work, hero, text, outcome)    after a DM answer to a player's words: ask, move, beat, publish
    asked(game, content, text, events) -> [figure ids]   who spoke a line in the answer or is named by the words
    moved(old, score) -> int                   the new view: the rounded score, at most one step from the old

After every `player_says` answer, each figure that is not a hero and spoke a line in it, or that the player's words
name (a word of its name, on the board in the party's sight), is asked about: one `clef` ask, one `score` question
each. The view moves one step at most (None counts as NEUTRAL): one sentence never turns hate into love. A changed
view is the quiet state beat `feels` (`who`, `feels`). No decider, a failed ask or a failed answer: nothing changes.
"""

import re

from game.rules import sight
from game.rules.board import standing

CRITERIA = ["hates the heroes", "dislikes the heroes", "neutral", "likes the heroes", "loves the heroes"]
NEUTRAL = 2
VIEWS = ("hates the party", "dislikes the party", "neutral about the party", "likes the party", "loves the party")
PERSONA_CHARS = 240
QUESTION_ID = re.compile(r"[A-Za-z0-9_.-]+")


def after_answer(work, hero: str, text: str, outcome) -> None:
    decider = work.stage.decider
    if decider is None or outcome.failed:
        return
    game = work.game
    ids = asked(game, work.content, text, outcome.events)
    if not ids:
        return
    lines = _lines(outcome.events)
    questions = {fid: _question(game.figures[fid].name) for fid in ids}
    prompt = state_of(game, work.content, hero, text, lines, ids)
    table = getattr(work, "table", None)
    bg = getattr(table, "_bg", None)
    if bg is None:
        answers = decider.ask("clef", prompt, questions)
        if not isinstance(answers, dict):
            return
        for fid in ids:
            _settle(work.stage, fid, answers.get(fid))
        work.publish()
        return
    generation = work.generation

    def _run() -> None:
        answers = decider.ask("clef", prompt, questions)
        if not isinstance(answers, dict):
            return
        _apply_to_table(table, generation, ids, answers)

    bg.submit(_run)


def _apply_to_table(table, generation: int, ids: list[str], answers: dict) -> None:
    with table.lock:
        if table.generation != generation:
            return
        events = []
        for fid in ids:
            fig = table.game.figures.get(fid)
            if fig is None:
                continue
            new = _next_feels(fig.feels, answers.get(fid))
            if new is None or new == fig.feels:
                continue
            fig.feels = new
            events.append({"kind": "state", "what": "feels", "who": fid, "feels": new, "state": table.view(table.game)})
        if events:
            table.publish(events)


def asked(game, content, text: str, events) -> list[str]:
    """Who spoke a line in the answer (not a hero, not the narrator), then whom the words name, each once."""
    ids = []
    for event in events:
        fig = game.figures.get(event.get("by", "")) if event.get("kind") == "line" else None
        if fig is not None and fig.side != "hero":
            ids.append(fig.id)
    shown = sight.in_sight(game, content)
    ids += [
        fig.id
        for fig in game.here()
        if fig.id in shown and standing(fig) and fig.side != "hero" and _named(fig, text, content)
    ]
    return [fid for fid in dict.fromkeys(ids) if QUESTION_ID.fullmatch(fid)]


def moved(old: int | None, score: float) -> int:
    base = NEUTRAL if old is None else old
    target = int(min(4.0, max(0.0, score)) + 0.5)
    return base + max(-1, min(1, target - base))


def state_of(game, content, hero: str, text: str, lines: list[str], ids: list[str]) -> str:
    zone = content.zones[game.zone]
    act = content.act
    name = game.figures[hero].name if hero in game.figures else hero
    parts = [
        f"Story: {act.name} ({act.tone}) in {zone.name}. The heroes are the players' party.",
        f'{name} said: "{text}"',
    ]
    if lines:
        parts.append("The answer:\n" + "\n".join(lines))
    people = [_person(game.figures[fid], content) for fid in ids]
    parts.append("The people:\n" + "\n".join(people))
    return "\n\n".join(parts)


def _person(fig, content) -> str:
    person = content.act.people.get(fig.id)
    persona = " ".join(person.persona.split())[:PERSONA_CHARS] if person and person.persona else fig.kind
    before = "no view yet" if fig.feels is None else VIEWS[fig.feels]
    return f"- {fig.name}: {persona} Before this: {before}."


def _question(name: str) -> dict:
    return {
        "type": "score",
        "instructions": f"After this, how does {name} feel about the heroes? Stay in character.",
        "criteria": CRITERIA,
    }


def _lines(events) -> list[str]:
    return [f'{e.get("name", "")}: "{e.get("text", "")}"' for e in events if e.get("kind") == "line"]


def _named(fig, text: str, content) -> bool:
    """A word of the figure's name (capitalised, three letters or more, not a thing's or a kind's word) is in the
    player's words."""
    said = set(re.findall(r"[a-z]+", text.lower()))
    things = set(content.items) | set(content.kinds)
    for word in fig.name.split():
        plain = word.lower().strip(".,'")
        if word[:1].isupper() and len(plain) >= 3 and plain not in things and plain in said:
            return True
    return False


def _next_feels(old: int | None, answer) -> int | None:
    try:
        score = float(answer["score"])
    except (TypeError, KeyError, ValueError):
        return None
    return moved(old, score)


def _settle(stage, fid: str, answer) -> None:
    fig = stage.game.figures[fid]
    new = _next_feels(fig.feels, answer)
    if new is None or new == fig.feels:
        return
    fig.feels = new
    stage.record("state", what="feels", who=fid, feels=new)
