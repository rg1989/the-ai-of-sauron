"""The party of a counted campaign fight as it stands in the story (tools/odds.py --campaign): the heroes' level,
how many heroes, the act's people who fight beside them, and the foes where the story moves them.

    Party(level=1, friends=(), moved=False)    --level, --friends, --moved
    parties(content, heroes) -> [(hero id, ...)]   --heroes: hero ids, or a number of heroes (1 or 2): every party
                                               of that many ready heroes (default: every pair)
    sheets_at(content, heroes, level) -> {hero: sheet}   copies of the sheets, levelled up with the game's own
                                               level_up (game/rules/levels.py; the picks a level asks for are left
                                               unmade, as the churchyard's builder counted)
    move_foes(content, foes) -> {foe: (zone, cell)}      where each foe's last story move sends it
                                               (game/rules/story_moves.py), or where the act places it
    join(game, friends)                        the friends follow the party on the friend side (as join_party)
"""

import copy
from dataclasses import dataclass
from itertools import combinations

from game.content.model import Content
from game.rules.levels import level_up
from game.state.model import Game

MOST = 2  # heroes a counted party holds (the table's seats)


@dataclass(frozen=True)
class Party:
    level: int = 1
    friends: tuple[str, ...] = ()
    moved: bool = False


TODAY = Party()  # the default: level-1 heroes alone, the foes where the act puts them


def parties(content: Content, heroes: str | None) -> list[tuple[str, ...]]:
    ready = content.act.ready_heroes
    if not heroes:
        return list(combinations(ready, MOST))
    if heroes.strip().isdigit():
        size = int(heroes)
        if not 1 <= size <= MOST:
            raise SystemExit(f"--heroes takes a number from 1 to {MOST}, or hero ids, not {heroes!r}")
        return list(combinations(ready, size))
    party = tuple(h.strip() for h in heroes.split(","))
    if not 1 <= len(party) <= MOST or any(h not in content.heroes for h in party):
        raise SystemExit(f"--heroes takes one or two ready hero ids of the act, or a number, not {heroes!r}")
    return [party]


def sheets_at(content: Content, heroes, level: int) -> dict[str, dict]:
    out = {}
    for hero in heroes:
        sheet = copy.deepcopy(content.heroes[hero])
        while int(sheet.get("level", 1)) < level:
            level_up(sheet, content)
        out[hero] = sheet
    return out


def move_foes(content: Content, foes) -> dict[str, tuple]:
    out = {}
    for foe in foes:
        person = content.act.people[foe]
        last = person.moves[-1] if person.moves else None
        out[foe] = (last["zone"], tuple(last["cell"])) if last else (person.zone, person.cell)
    return out


def join(game: Game, friends) -> None:
    for fid in friends:
        fig = game.figures.get(fid)
        if fig is None:
            raise SystemExit(f"The act places nobody called {fid!r} to stand with the party.")
        fig.side, fig.follows = "friend", "party"


def text(party: Party) -> str:
    friends = f"; friends {', '.join(party.friends)}" if party.friends else ""
    moved = "; the foes where the story moves them" if party.moved else ""
    return f"heroes at level {party.level}{friends}{moved}"
