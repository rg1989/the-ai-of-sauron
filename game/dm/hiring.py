"""A guide the player asked for that the reply did not bring (play-3 break_it: "Is there anyone around who could guide
us down the old well?" and "You there! Will you join us as our guide, for a pie?" were answered "none in sight"
three times; in the run before, the DM spawned Peep, she joined and went down the well with the party). Outside a
fight, when the player's words ask for a guide, a helper or someone to hire (a request: "a guide", "guide us",
"anyone who could lead us", "hire"; not "the guide rope"), and do not name someone of the act (words to the
Professor or Folio are theirs to answer; a name counts when written with a capital):

- nobody new stands here and the reply spawned nobody: the repair round is told the spawn step (a spawnable kind
  the act already has people of, so the place plausibly has one, beside the hero who asked, neutral, with a new
  name), then to let them answer;
- a newcomer stands here, not yet with the party, and the words hire them: the repair round is told the join_party
  step. A hired guide follows the party through every exit (game/rules/travel.py).

    missed_hire(before, after, content, hero_id, said) -> problem | None    before/after: the game as the answer
                                                                            found it, and after the reply's steps
"""

import json
import re
from collections import Counter

from game.content.model import Content
from game.dm.scene_words import catalogue_words, common_words, name_parts
from game.dm.words import ADJECTIVES, THINGS, WORD, bare
from game.dm.words_who import ALWAYS_CAPS
from game.state.model import Game

HELPERS = r"(guides?|helpers?|porters?|escorts?|sell-?swords?|mercenar(y|ies))"
GUIDE = re.compile(
    rf"\b(hire|hired|hiring)\b"
    rf"|\b(a|an|any|some|our|another|local)\s+{HELPERS}\b"
    r"|\b(guide|lead|escort|show)\s+us\b"
    r"|\b(some|any)(one|body)\b[^.?!]*\b(guide|lead|escort|help|show|carry)\b",
    re.I,
)
HIRE = re.compile(r"\b(join|hire|hired|come with|come along|follow|lead us|guide us|be our)\b", re.I)
CLAUSE = re.compile(r"[.!?;:,—–]+|\b(?:and|but|then|so)\b", re.I)
NEGATION = re.compile(
    r"n['’]t\b|\b(?:not|never|no|nobody|none|refuse[sd]?|declin(?:e|es|ed)|without|rather\s+than|instead\s+of)\b",
    re.I,
)
NAMES = {"kobold": ("Peep", "Skitter", "Wick", "Dib", "Tock", "Pib")}  # names the DM may take, by kind


def missed_hire(
    before: Game, after: Game, content: Content, hero_id: str | None, said: str | None, ctx=None
) -> str | None:
    hero = before.figures.get(hero_id) if hero_id else None
    if hero is None or not said or before.fight is not None or (ctx is not None and ctx.result is not None):
        return None
    if not _unnegated(GUIDE, said):
        return None
    if _names_someone_of_the_act(said, content):
        return None  # words to the Professor, Folio or Nib: theirs to answer
    if any(f.follows == "party" and _newcomer(f, content) for f in after.here()):
        return None  # a guide already goes with the party
    if any(_newcomer(f, content) and f.id not in before.figures for f in after.here()):
        return None  # the reply brought someone: they answer first
    waiting = [f for f in before.here() if _newcomer(f, content)]
    if not waiting:
        return _spawn_problem(before, content, hero)
    if _unnegated(HIRE, said) and not _joined(before, after):
        return _join_problem(hero, waiting[-1])
    return None


def _unnegated(pattern: re.Pattern, said: str) -> bool:
    """At least one match whose leading clause does not negate it ("We do not need a guide", "I refuse to hire him")."""
    return any(not NEGATION.search(CLAUSE.split(said[: m.start()])[-1]) for m in pattern.finditer(said))


def _newcomer(fig, content: Content) -> bool:
    """Someone the DM spawned in play: not a hero, not a person the act places."""
    return fig.side != "hero" and fig.status == "here" and fig.id not in content.act.people


def _names_someone_of_the_act(said: str, content: Content) -> bool:
    tokens = WORD.findall(said)
    capitals = {bare(w).lower() for w in tokens if w[:1].isupper()}
    low_words = {bare(w).lower() for w in tokens}
    skip = common_words(content) | catalogue_words(content) | ALWAYS_CAPS | THINGS | ADJECTIVES
    for person in content.act.people.values():
        parts = set(name_parts(person.name))
        if (parts & capitals) or ((parts - skip) & low_words):
            return True
    return False


def _joined(before: Game, after: Game) -> bool:
    return any(f.follows == "party" and before.figures.get(f.id, f).follows != "party" for f in after.here())


def _spawn_problem(game: Game, content: Content, hero) -> str | None:
    kind = _likely_kind(content)
    if kind is None:
        return None
    taken = {f.name for f in game.figures.values()} | {p.name for p in content.act.people.values()}
    name = next((n for n in NAMES.get(kind, ()) if n not in taken), None)
    step = {"do": {"act": "spawn", "kind": kind, "name": name or "<a new name>", "near": hero.id, "side": "neutral"}}
    free = f"{name} is free" if name else "give a fitting one"
    return (
        f"{hero.name}'s player asks for someone to guide or help them, and the reply brought nobody: this place can "
        f"have one. Send this step first (the name is yours to change: {free}), then let them speak and "
        f"offer to come along: {json.dumps(step)}"
    )


def _likely_kind(content: Content) -> str | None:
    """The talking spawnable kind the act has most people of (never mute/few-word beasts or dead), else None."""
    kinds = sorted(
        k for k, kind in content.kinds.items() if kind.get("spawnable") and kind.get("voice_of") not in ("none", "few")
    )
    if not kinds:
        return None
    count = Counter(p.kind for p in content.act.people.values())
    return max(kinds, key=lambda k: (count[k], -kinds.index(k)))


def _join_problem(hero, guide) -> str:
    step = {"do": {"act": "join_party", "who": guide.id}}
    return (
        f"{hero.name}'s player hires {guide.name}, and the reply did not take them on: {guide.name} agrees. Send "
        f"this step after their answer: {json.dumps(step)}"
    )
