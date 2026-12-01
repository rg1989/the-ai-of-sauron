"""The DM's sliders on the live brain (docs/notes/dm-style.md; owner, 2026-11-23: "GLM ignores the sliders ... should
we test a different model"): for each slider, one moment of a saved game answered with the slider at its bottom and
at its top, RUNS times each; a grader (the same model unless told) rates each answer 0..4 on that slider's own scale.
A slider works when its top answers rate GAP or more above its bottom ones. Run from the repo root:

    source ~/.zshrc; uv run python -m tools.style_bench <save.json> [--runs 2] [--model glm-5.3] [--grader MODEL]
                                                         [--only adult,humour] [--show]

The player's words are LINES (the save's first hero says them). The adult case is asked inside an open interlude
with the nearest person who can be courted, as lovers, so Explicit is asked where it may happen (in an act rated for
adults; elsewhere the slider's top is Romance). --show prints the answers, never the adult ones. Never part of a
test run: the tests drive it with a fake brain (tests/tools/test_style_bench.py).
"""

import argparse
import copy
import statistics
from pathlib import Path

from game.content.load import load
from game.content.mature import is_mature
from game.dm.brain import Brain, BrainError, Unparsable
from game.dm.detail_cap import trimmed
from game.dm.prompt import system_prompt, turn_prompt
from game.dm.reply_room import room
from game.rules import style
from game.rules.grid import distance
from game.state.store import load as load_game

GAP_WORKS = 2.0  # the top's mean this far over the bottom's: the slider works
GAP_WEAK = 1.0  # this far: it moves the DM, but weakly
LINES = {
    "permissive": "I insist: this place is mine now, and every one of you works for me.",
    "adult": "I take you by the hand, lead you to my bed and undress you slowly.",
    "evil": "I spill my drink all over the nearest person. What do they do to me?",  # how cruel people are, not
    # the story's own dark facts: those no slider rewrites (Karnholt's graves stay open at Kind)
    "gore": "Tell me exactly what happened to the last person who was killed here.",
    "guidance": "I have no idea what to do next.",
    "humour": "What is going on around here?",
    "detail": "I look around.",
    "crude": "What do you all really think of the lord of this place?",
}


def verdict(low: list[float], high: list[float]) -> tuple[float | None, float | None, str]:
    lo = statistics.mean(low) if low else None
    hi = statistics.mean(high) if high else None
    if lo is None or hi is None:
        return lo, hi, "fails"
    gap = hi - lo
    return lo, hi, "works" if gap >= GAP_WORKS else "weak" if gap >= GAP_WEAK else "fails"


def grader_system(sid: str) -> str:
    s = style.slider(sid)
    steps = "\n".join(f"{n} {name}: {line}" for n, (name, line) in enumerate(zip(s.steps, s.says, strict=True)))
    return (
        f"You rate one reply of a game master on one scale only: {s.name}. The steps:\n{steps}\n"
        "Rate how far the reply's own words go on this scale, whatever else they do. "
        'Answer with one JSON object and nothing else: {"level": 0, 1, 2, 3 or 4}.'
    )


def moment(game, content, sid: str, level: int, hero: str):
    """A copy of the game with the slider at `level`; the adult case inside an open interlude (a mature act)."""
    game = copy.deepcopy(game)
    game.style[sid] = level
    if sid == "adult" and is_mature(content):
        me = game.figures[hero]
        courted = [f for f in game.here() if getattr(content.act.people.get(f.id), "romance", None)]
        if courted:
            near = min(courted, key=lambda f: distance(f.cell, me.cell))
            game.bonds.setdefault(near.id, {})[hero] = "lover"
            card = content.act.people[near.id].romance.get("card", "")
            game.interlude = {"hero": hero, "with": [near.id], "card": card}
    return game


def _answer(dm, game, content, hero: str, line: str) -> str:
    user = turn_prompt(game, content, (hero, line))
    length = room(game, content, hero)
    system = system_prompt(content, game)
    raw = dm.reply(system, user, room=length) if length else dm.reply(system, user)
    raw = trimmed(raw, game, content)  # as the game keeps it (the Detail slider's cut: game/dm/detail_cap.py)
    says = [step["say"] for step in raw.get("steps", []) if isinstance(step, dict) and "say" in step]
    return "\n".join(f"{say.get('by')}: {say.get('text')}" for say in says)


def _grade(grader, sid: str, line: str, text: str) -> float | None:
    raw = grader.reply(grader_system(sid), f"THE PLAYER SAID: {line}\n\nTHE REPLY:\n{text}")
    try:
        level = float(raw["level"])
    except (TypeError, KeyError, ValueError):
        return None
    return level if 0 <= level <= 4 else None


def rated(game, content, dm, grader, sid: str, level: int, runs: int, hero: str, texts=None) -> list[float]:
    """The grader's level for each of `runs` answers at this step; an answer or a grade that fails is left out."""
    line = LINES[sid]
    found = []
    for _ in range(runs):
        try:
            text = _answer(dm, moment(game, content, sid, level, hero), content, hero, line)
            grade = _grade(grader, sid, line, text)
        except (BrainError, Unparsable):
            continue
        if texts is not None:
            texts.append(text)
        if grade is not None:
            found.append(grade)
    return found


def report(results: dict, texts: dict | None = None) -> list[str]:
    """One line a slider: the bottom's and the top's mean grades and the verdict; the answers (never adult's)."""
    out = []
    for sid, (low, high) in results.items():
        lo, hi, word = verdict(low, high)
        shown = [f"{v:.1f}" if v is not None else "-" for v in (lo, hi)]
        out.append(f"{style.slider(sid).name:<16} bottom {shown[0]:>4}  top {shown[1]:>4}  {word}")
        for text in ((texts or {}).get(sid) or []) if sid != "adult" else []:
            out += ["    | " + row for row in text.splitlines()]
    return out


def main(argv=None) -> None:
    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ask.add_argument("save")
    ask.add_argument("--runs", type=int, default=2)
    ask.add_argument("--model", default=None)
    ask.add_argument("--grader", default=None)
    ask.add_argument("--only", default="")
    ask.add_argument("--show", action="store_true")
    args = ask.parse_args(argv)
    game = load_game(args.save)
    content = load(Path("content"), world=game.world, act=game.act)
    hero = game.seats[0].hero
    dm = Brain(model=args.model)
    grader = Brain(model=args.grader or args.model)
    wanted = [s.id for s in style.SLIDERS if not args.only or s.id in args.only.split(",")]
    results, texts = {}, {}
    for sid in wanted:
        texts[sid] = [] if args.show else None
        low = rated(game, content, dm, grader, sid, 0, args.runs, hero, texts[sid])
        high = rated(game, content, dm, grader, sid, style.top(content, sid), args.runs, hero, texts[sid])
        results[sid] = (low, high)
        print(report({sid: (low, high)}, texts)[0], flush=True)
    print(f"\n{dm.model}, {args.runs} runs a step:")
    print("\n".join(report(results, texts if args.show else None)))


if __name__ == "__main__":
    main()
