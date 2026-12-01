"""A romance's own rules, in code (final play of The Invitation: Ilona, who warms slowly, went from warm to lover in
two replies, and a pace written as words held nothing back). Counted in events, never in time.

A talk is one DM reply to a hero's player's words in which a person with a romance has a line (Game.talks,
"<person>:<hero>"). A bond moves up at most once in PACES[pace] talks: the first move up is free; after it, the next
waits until that many talks have been counted since (Game.bond_up keeps the count at the last move up; the reply
the bond comes in counts as a talk when it answers that hero's player). Moving down is always allowed. A romance's
`limit` ("warm" or "close") is as far as the bond ever goes.

    PACES                                         quick 1, steady 2, slow 4
    after_answer(game, content, hero, said, outcome)   a DM answer to a player's words: its talks are counted
                                                  (game/table/director.py, before the answer is published)
    count_talks(game, content, hero, events)      each person of a romance with a line in the events: one talk
    why_not(game, content, hero, person, to, talking) -> str | None   the reason a move up is refused now
    moved_up(game, hero, person, talking)         the count at this move up is kept
"""

from game.content.mature import romance_of
from game.content.model import Content
from game.state.model import Game
from game.state.romance import BONDS, LIMITS, bond_of

PACES = {"quick": 1, "steady": 2, "slow": 4}
ADVERBS = {"quick": "quickly", "steady": "steadily", "slow": "slowly"}


def _key(person: str, hero: str) -> str:
    return f"{person}:{hero}"


def after_answer(game: Game, content: Content, hero, said, outcome) -> None:
    if hero and said and not outcome.failed:
        count_talks(game, content, hero, outcome.events)


def count_talks(game: Game, content: Content, hero: str, events: list[dict]) -> None:
    spoke = {e.get("by") for e in events if e.get("kind") == "line" and romance_of(content, str(e.get("by")))}
    for person in sorted(p for p in spoke if p != hero):
        game.talks[_key(person, hero)] = game.talks.get(_key(person, hero), 0) + 1
    # If bond moved up in a turn where the NPC had no say line, clamp bond_up to talks so it does not sit 1 ahead.
    for key, at in list(game.bond_up.items()):
        if key.endswith(f":{hero}") and at > game.talks.get(key, 0):
            game.bond_up[key] = game.talks.get(key, 0)


def _now(game: Game, hero: str, person: str, talking: bool) -> int:
    return game.talks.get(_key(person, hero), 0) + (1 if talking else 0)


def why_not(game: Game, content: Content, hero: str, person: str, to: str, talking: bool) -> str | None:
    romance = romance_of(content, person) or {}
    names = (game.figures[person].name, game.figures[hero].name)
    limit = romance.get("limit")
    until = romance.get("limit_until")
    lifted = isinstance(until, dict) and until.get("quest") and game.quests.get(until["quest"]) == "done"
    if not lifted and limit in LIMITS and BONDS.index(to) > BONDS.index(limit):
        return (
            f"{names[0]} goes no further than {limit} in this story: leave bond out, and let the answer show in words."
        )
    last = game.bond_up.get(_key(person, hero))
    pace = romance.get("pace", "quick")
    left = PACES.get(pace, 1) - (_now(game, hero, person, talking) - last) if last is not None else 0
    if left <= 0:
        return None
    talks = "talk" if left == 1 else "talks"
    return (
        f"{names[0]} warms {ADVERBS.get(pace, pace)}: the bond with {names[1]} moves up again only after {left} more "
        f"{talks} between them. Keep it {bond_of(game, hero, person)} and let it show in words."
    )


def moved_up(game: Game, hero: str, person: str, talking: bool) -> None:
    game.bond_up[_key(person, hero)] = _now(game, hero, person, talking)
